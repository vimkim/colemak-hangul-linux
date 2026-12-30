"""SSOT loader and validator for spec/colemakp.json."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

DEFAULT_SPEC_PATH = Path(__file__).resolve().parent.parent / "spec" / "colemakp.json"
PRINTABLE_ASCII = frozenset(chr(c) for c in range(0x21, 0x7F))


@dataclass(frozen=True)
class LayerPair:
    """Base and shifted single-character outputs for a key."""

    base: str
    shift: str


@dataclass(frozen=True)
class KeySpec:
    """Normative ANSI-104 key entry from spec/colemakp.json."""

    code: str
    hid: str
    scancode: str
    row: int
    col: int
    qwerty: LayerPair
    colemak: LayerPair
    colemakp: LayerPair
    origin: str

    def pair_for(self, profile: str) -> LayerPair:
        """Return LayerPair for qwerty, colemak, or colemakp."""
        if profile == "qwerty":
            return self.qwerty
        if profile == "colemak":
            return self.colemak
        if profile == "colemakp":
            return self.colemakp
        raise ValueError(f"Unknown profile {profile!r}")


@dataclass(frozen=True)
class ColemakSpec:
    """Parsed colemakp SSOT specification."""

    name: str
    title: str
    version: str
    base_layout: str
    geometry: str
    layers: tuple[str, ...]
    altgr: object
    keys: tuple[KeySpec, ...]
    extensions: dict[str, object]

    def by_code(self) -> dict[str, KeySpec]:
        """Return key entries indexed by W3C KeyboardEvent.code."""
        return {key.code: key for key in self.keys}


def _parse_pair(raw: dict[str, object], label: str) -> LayerPair:
    base = str(raw["base"])
    shift = str(raw["shift"])
    if len(base) != 1 or len(shift) != 1:
        raise ValueError(f"{label}: expected single-char base/shift, got {base!r}/{shift!r}")
    return LayerPair(base=base, shift=shift)


def load_spec(path: Path | None = None) -> ColemakSpec:
    """Load and validate spec/colemakp.json."""
    target = path or DEFAULT_SPEC_PATH
    raw = json.loads(target.read_text(encoding="utf-8"))
    keys = tuple(
        KeySpec(
            code=str(entry["code"]),
            hid=str(entry["hid"]),
            scancode=str(entry["scancode"]),
            row=int(entry["row"]),
            col=int(entry["col"]),
            qwerty=_parse_pair(entry["qwerty"], f"{entry['code']}.qwerty"),
            colemak=_parse_pair(entry["colemak"], f"{entry['code']}.colemak"),
            colemakp=_parse_pair(entry["colemakp"], f"{entry['code']}.colemakp"),
            origin=str(entry["origin"]),
        )
        for entry in raw["keys"]
    )
    spec = ColemakSpec(
        name=str(raw["name"]),
        title=str(raw["title"]),
        version=str(raw["version"]),
        base_layout=str(raw["base_layout"]),
        geometry=str(raw["geometry"]),
        layers=tuple(str(layer) for layer in raw["layers"]),
        altgr=raw.get("altgr"),
        keys=keys,
        extensions=dict(raw["extensions"]),
    )
    validate_spec(spec)
    return spec


def validate_spec(spec: ColemakSpec) -> None:
    """Validate structural and bijection invariants required by colemakp v1.0.0."""
    if spec.name != "colemakp":
        raise ValueError(f"Expected spec name 'colemakp', got {spec.name!r}")
    if spec.geometry != "ANSI-104":
        raise ValueError(f"Expected geometry 'ANSI-104', got {spec.geometry!r}")
    if spec.layers != ("base", "shift"):
        raise ValueError(f"Expected layers ('base', 'shift'), got {spec.layers!r}")
    if spec.altgr is not None:
        raise ValueError(f"Expected altgr to be null for Korean IME safety, got {spec.altgr!r}")
    if len(spec.keys) != 47:
        raise ValueError(f"Expected 47 keys, got {len(spec.keys)}")

    codes = [k.code for k in spec.keys]
    if len(set(codes)) != 47:
        raise ValueError("Duplicate key codes found in spec")

    for profile in ("qwerty", "colemak", "colemakp"):
        chars: set[str] = set()
        for key in spec.keys:
            pair = key.pair_for(profile)
            chars.add(pair.base)
            chars.add(pair.shift)
        if chars != PRINTABLE_ASCII:
            missing = sorted(PRINTABLE_ASCII - chars)
            extra = sorted(chars - PRINTABLE_ASCII)
            raise ValueError(
                f"Profile {profile!r} violates 94-ASCII bijection: missing={missing}, extra={extra}"
            )

    origins = {"unchanged": 0, "colemak": 0, "colemakp_swap": 0}
    for key in spec.keys:
        if key.origin not in origins:
            raise ValueError(f"Unexpected origin {key.origin!r} on {key.code}")
        origins[key.origin] += 1
        if key.origin == "colemakp_swap":
            if (key.colemakp.base, key.colemakp.shift) != (key.colemak.shift, key.colemak.base):
                raise ValueError(f"{key.code}: colemakp_swap must invert colemak base/shift")
        elif key.colemakp != key.colemak:
            raise ValueError(f"{key.code}: non-swap key must match colemak")

    if origins != {"unchanged": 17, "colemak": 17, "colemakp_swap": 13}:
        raise ValueError(f"Unexpected origin counts: {origins}")
