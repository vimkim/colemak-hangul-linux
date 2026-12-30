"""XKB layout, custom type, evdev.xml, and keymap generator from spec/colemakp.json."""

from __future__ import annotations

from pathlib import Path

from . import (
    HANGUL_XKB_METADATA,
    HANGUL_XKB_VARIANTS,
    VARIANT_METADATA,
    VARIANTS,
    resolve_variant,
)
from .spec import ColemakSpec, KeySpec

MANAGED_MARKER = "Managed by colemak-hangul-linux"

# Authoritative mapping from W3C KeyboardEvent.code to (XKB key name, evdev XKB keycode).
W3C_TO_XKB: dict[str, tuple[str, int]] = {
    # Row 1 (number row, 13 keys)
    "Backquote": ("<TLDE>", 49),
    "Digit1": ("<AE01>", 10),
    "Digit2": ("<AE02>", 11),
    "Digit3": ("<AE03>", 12),
    "Digit4": ("<AE04>", 13),
    "Digit5": ("<AE05>", 14),
    "Digit6": ("<AE06>", 15),
    "Digit7": ("<AE07>", 16),
    "Digit8": ("<AE08>", 17),
    "Digit9": ("<AE09>", 18),
    "Digit0": ("<AE10>", 19),
    "Minus": ("<AE11>", 20),
    "Equal": ("<AE12>", 21),
    # Row 2 (top alpha row, 13 keys)
    "KeyQ": ("<AD01>", 24),
    "KeyW": ("<AD02>", 25),
    "KeyE": ("<AD03>", 26),
    "KeyR": ("<AD04>", 27),
    "KeyT": ("<AD05>", 28),
    "KeyY": ("<AD06>", 29),
    "KeyU": ("<AD07>", 30),
    "KeyI": ("<AD08>", 31),
    "KeyO": ("<AD09>", 32),
    "KeyP": ("<AD10>", 33),
    "BracketLeft": ("<AD11>", 34),
    "BracketRight": ("<AD12>", 35),
    "Backslash": ("<BKSL>", 51),
    # Row 3 (home row, 11 keys)
    "KeyA": ("<AC01>", 38),
    "KeyS": ("<AC02>", 39),
    "KeyD": ("<AC03>", 40),
    "KeyF": ("<AC04>", 41),
    "KeyG": ("<AC05>", 42),
    "KeyH": ("<AC06>", 43),
    "KeyJ": ("<AC07>", 44),
    "KeyK": ("<AC08>", 45),
    "KeyL": ("<AC09>", 46),
    "Semicolon": ("<AC10>", 47),
    "Quote": ("<AC11>", 48),
    # Row 4 (bottom alpha row, 10 keys)
    "KeyZ": ("<AB01>", 52),
    "KeyX": ("<AB02>", 53),
    "KeyC": ("<AB03>", 54),
    "KeyV": ("<AB04>", 55),
    "KeyB": ("<AB05>", 56),
    "KeyN": ("<AB06>", 57),
    "KeyM": ("<AB07>", 58),
    "Comma": ("<AB08>", 59),
    "Period": ("<AB09>", 60),
    "Slash": ("<AB10>", 61),
}

SPECIAL_KEYCODES = {
    "ShiftLeft": 50,
    "AltLeft": 64,
    "CapsLock": 66,
    "AltRight": 108,
    "Hangul": 130,
}

# Complete 94-character printable ASCII to XKB keysym name map.
CHAR_TO_KEYSYM: dict[str, str] = {
    **{chr(c): chr(c) for c in range(ord("0"), ord("9") + 1)},
    **{chr(c): chr(c) for c in range(ord("A"), ord("Z") + 1)},
    **{chr(c): chr(c) for c in range(ord("a"), ord("z") + 1)},
    "!": "exclam",
    '"': "quotedbl",
    "#": "numbersign",
    "$": "dollar",
    "%": "percent",
    "&": "ampersand",
    "'": "apostrophe",
    "(": "parenleft",
    ")": "parenright",
    "*": "asterisk",
    "+": "plus",
    ",": "comma",
    "-": "minus",
    ".": "period",
    "/": "slash",
    ":": "colon",
    ";": "semicolon",
    "<": "less",
    "=": "equal",
    ">": "greater",
    "?": "question",
    "@": "at",
    "[": "bracketleft",
    "\\": "backslash",
    "]": "bracketright",
    "^": "asciicircum",
    "_": "underscore",
    "`": "grave",
    "{": "braceleft",
    "|": "bar",
    "}": "braceright",
    "~": "asciitilde",
}


def keysym_for_char(ch: str) -> str:
    """Return the XKB keysym name for a printable ASCII character."""
    sym = CHAR_TO_KEYSYM.get(ch)
    if sym is None:
        raise ValueError(f"Unsupported printable character for XKB keysym: {ch!r}")
    return sym


def _key_type(key: KeySpec, profile: str, ctrl_preserve: bool) -> str:
    pair = key.pair_for(profile)
    if pair.base.isalpha() and pair.shift.isalpha():
        return "ALPHABETIC"
    if profile == "colemakp" and key.origin == "colemakp_swap" and ctrl_preserve:
        return "COLEMAKP_SWAP"
    return "TWO_LEVEL"


def _render_variant_block(
    spec: ColemakSpec,
    variant: str,
    ctrl_preserve: bool,
    is_default: bool,
) -> list[str]:
    meta = VARIANT_METADATA[variant]
    profile = str(meta["profile"])
    caps_bksp = bool(meta["capslock_as_backspace"])
    description = str(meta["xkb_description"])

    header = "default partial alphanumeric_keys" if is_default else "partial alphanumeric_keys"
    lines = [
        f'{header}',
        f'xkb_symbols "{variant}" {{',
        '    include "us(basic)"',
        f'    name[Group1] = "{description}";',
        "",
    ]

    for key in spec.keys:
        xkb_name, _ = W3C_TO_XKB[key.code]
        pair = key.pair_for(profile)
        base_sym = keysym_for_char(pair.base)
        shift_sym = keysym_for_char(pair.shift)
        key_type = _key_type(key, profile, ctrl_preserve)
        lines.append(
            f'    key {xkb_name:<6} {{ type[Group1] = "{key_type}", '
            f'[ {base_sym:<12}, {shift_sym:<12} ] }};'
        )

    lines.extend(
        [
            "",
            "    // Omit AltGr so Right Alt acts cleanly as Hangul toggle (spec altgr=null).",
            "    replace key <RALT> {",
            '        type[Group1] = "ONE_LEVEL",',
            "        symbols[Group1] = [ Hangul ]",
            "    };",
            "    key <HNGL> {",
            '        type[Group1] = "ONE_LEVEL",',
            "        symbols[Group1] = [ Hangul ]",
            "    };",
        ]
    )

    if caps_bksp:
        lines.extend(
            [
                "",
                "    // CapsLock -> BackSpace; Shift+CapsLock toggles Lock via explicit LockMods.",
                "    replace key <CAPS> {",
                '        type[Group1] = "TWO_LEVEL",',
                "        symbols[Group1] = [ BackSpace, Caps_Lock ],",
                "        actions[Group1] = [ NoAction(), LockMods(modifiers=Lock) ]",
                "    };",
            ]
        )

    lines.append("};")
    return lines


def _render_hangul_variant_block(
    spec: ColemakSpec,
    hangul_variant: str,
    ctrl_preserve: bool,
) -> list[str]:
    meta = HANGUL_XKB_METADATA[hangul_variant]
    caps_bksp = bool(meta["capslock_as_backspace"])
    description = str(meta["xkb_description"])

    lines = [
        "partial alphanumeric_keys",
        f'xkb_symbols "{hangul_variant}" {{',
        '    include "us(basic)"',
        f'    name[Group1] = "{description}";',
        "",
        "    // Invert only the 13 colemakp_swap keys (`1234567890 and [ ]) so Hangul matches English.",
    ]

    for key in spec.keys:
        if key.origin != "colemakp_swap":
            continue
        xkb_name, _ = W3C_TO_XKB[key.code]
        pair = key.pair_for("colemakp")
        base_sym = keysym_for_char(pair.base)
        shift_sym = keysym_for_char(pair.shift)
        key_type = "COLEMAKP_SWAP" if ctrl_preserve else "TWO_LEVEL"
        lines.append(
            f'    key {xkb_name:<6} {{ type[Group1] = "{key_type}", '
            f'[ {base_sym:<12}, {shift_sym:<12} ] }};'
        )

    lines.extend(
        [
            "",
            "    // Omit AltGr so Right Alt acts cleanly as Hangul toggle (spec altgr=null).",
            "    replace key <RALT> {",
            '        type[Group1] = "ONE_LEVEL",',
            "        symbols[Group1] = [ Hangul ]",
            "    };",
            "    key <HNGL> {",
            '        type[Group1] = "ONE_LEVEL",',
            "        symbols[Group1] = [ Hangul ]",
            "    };",
        ]
    )

    if caps_bksp:
        lines.extend(
            [
                "",
                "    // CapsLock -> BackSpace; Shift+CapsLock toggles Lock via explicit LockMods.",
                "    replace key <CAPS> {",
                '        type[Group1] = "TWO_LEVEL",',
                "        symbols[Group1] = [ BackSpace, Caps_Lock ],",
                "        actions[Group1] = [ NoAction(), LockMods(modifiers=Lock) ]",
                "    };",
            ]
        )

    lines.append("};")
    return lines


def render_symbols(spec: ColemakSpec, ctrl_preserve: bool = False) -> str:
    """Render symbols/colemak_hangul containing all four Latin variants and two Hangul base variants."""
    if len(W3C_TO_XKB) != 47:
        raise RuntimeError(f"Expected 47 W3C->XKB mappings, got {len(W3C_TO_XKB)}")
    for key in spec.keys:
        if key.code not in W3C_TO_XKB:
            raise ValueError(f"Missing XKB keycode mapping for {key.code}")

    blocks = [
        f"// {MANAGED_MARKER} (spec v{spec.version}, ctrl_preserve={str(ctrl_preserve).lower()})",
        "// Generated from spec/colemakp.json; do not edit manually.",
        "",
    ]
    for idx, variant in enumerate(VARIANTS):
        blocks.extend(_render_variant_block(spec, variant, ctrl_preserve, is_default=(idx == 0)))
        blocks.append("")
    for hangul_variant in HANGUL_XKB_VARIANTS:
        blocks.extend(_render_hangul_variant_block(spec, hangul_variant, ctrl_preserve))
        blocks.append("")
    return "\n".join(blocks)


def render_types_colemak_hangul() -> str:
    """Render types/colemak_hangul defining COLEMAKP_SWAP for Ctrl/Alt chord preservation."""
    return f"""// {MANAGED_MARKER}
// Preserves Ctrl+<digit/bracket> and Alt+<digit/bracket> on colemakp Shift-swapped keys.
default partial xkb_types "colemak_hangul" {{
    type "COLEMAKP_SWAP" {{
        modifiers = Shift + Control + Mod1;
        map[None] = Level1;
        map[Shift] = Level2;
        map[Control] = Level2;
        map[Control+Shift] = Level1;
        map[Mod1] = Level2;
        map[Mod1+Shift] = Level1;
        map[Control+Mod1] = Level2;
        map[Control+Mod1+Shift] = Level1;
        preserve[Control] = Control;
        preserve[Control+Shift] = Control + Shift;
        preserve[Mod1] = Mod1;
        preserve[Mod1+Shift] = Mod1 + Shift;
        preserve[Control+Mod1] = Control + Mod1;
        preserve[Control+Mod1+Shift] = Control + Mod1 + Shift;
        level_name[Level1] = "Base";
        level_name[Level2] = "Shift";
    }};
}};
"""


def render_types_complete() -> str:
    """Render user types/complete merging standard types with colemak_hangul (no self-include)."""
    return f"""// {MANAGED_MARKER}
// Extends standard XKB complete types with COLEMAKP_SWAP without recursive self-include.
default xkb_types "complete" {{
    include "basic"
    include "mousekeys"
    include "pc"
    include "iso9995"
    include "level5"
    include "extra"
    include "numpad"
    include "colemak_hangul"
}};
"""


def render_evdev_xml() -> str:
    """Render rules/evdev.xml so GNOME/KDE/fcitx5 pickers discover colemak_hangul variants."""
    variant_nodes = []
    for variant in VARIANTS:
        desc = str(VARIANT_METADATA[variant]["xkb_description"])
        short_label = str(VARIANT_METADATA[variant]["short_label"])
        variant_nodes.append(
            f"""        <variant>
          <configItem>
            <name>{variant}</name>
            <shortDescription>{short_label}</shortDescription>
            <description>{desc}</description>
          </configItem>
        </variant>"""
        )
    for hangul_variant in HANGUL_XKB_VARIANTS:
        desc = str(HANGUL_XKB_METADATA[hangul_variant]["xkb_description"])
        short_label = str(HANGUL_XKB_METADATA[hangul_variant]["short_label"])
        variant_nodes.append(
            f"""        <variant>
          <configItem>
            <name>{hangul_variant}</name>
            <shortDescription>{short_label}</shortDescription>
            <description>{desc}</description>
          </configItem>
        </variant>"""
        )
    variants_block = "\n".join(variant_nodes)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!-- {MANAGED_MARKER} -->
<!DOCTYPE xkbConfigRegistry SYSTEM "xkb.dtd">
<xkbConfigRegistry version="1.1">
  <layoutList>
    <layout>
      <configItem>
        <name>colemak_hangul</name>
        <shortDescription>en</shortDescription>
        <description>English (Colemakp Hangul)</description>
        <countryList>
          <iso3166Id>US</iso3166Id>
        </countryList>
        <languageList>
          <iso639Id>eng</iso639Id>
        </languageList>
      </configItem>
      <variantList>
{variants_block}
      </variantList>
    </layout>
  </layoutList>
</xkbConfigRegistry>
"""


def render_full_keymap(variant: str = "colemakp", ctrl_preserve: bool = False) -> str:
    """Render a standalone xkb_keymap wrapper for xkbcomp testing or direct loading."""
    canonical = variant if variant in HANGUL_XKB_VARIANTS else resolve_variant(variant)
    types_include = 'include "complete"' if not ctrl_preserve else 'include "complete+colemak_hangul"'
    return f"""// {MANAGED_MARKER}
xkb_keymap {{
    xkb_keycodes  {{ include "evdev+aliases(qwerty)" }};
    xkb_types     {{ {types_include} }};
    xkb_compat    {{ include "complete" }};
    xkb_symbols   {{ include "pc+colemak_hangul({canonical})+inet(evdev)" }};
    xkb_geometry  {{ include "pc(pc104)" }};
}};
"""


def write_xkb_tree(dest_xkb_dir: Path, spec: ColemakSpec, ctrl_preserve: bool = False) -> list[Path]:
    """Write generated XKB tree under dest_xkb_dir and return written paths."""
    written: list[Path] = []

    symbols_path = dest_xkb_dir / "symbols" / "colemak_hangul"
    symbols_path.parent.mkdir(parents=True, exist_ok=True)
    symbols_path.write_text(render_symbols(spec, ctrl_preserve=ctrl_preserve), encoding="utf-8")
    written.append(symbols_path)

    evdev_xml_path = dest_xkb_dir / "rules" / "evdev.xml"
    evdev_xml_path.parent.mkdir(parents=True, exist_ok=True)
    evdev_xml_path.write_text(render_evdev_xml(), encoding="utf-8")
    written.append(evdev_xml_path)

    if ctrl_preserve:
        types_dir = dest_xkb_dir / "types"
        types_dir.mkdir(parents=True, exist_ok=True)

        hangul_types_path = types_dir / "colemak_hangul"
        hangul_types_path.write_text(render_types_colemak_hangul(), encoding="utf-8")
        written.append(hangul_types_path)

        complete_types_path = types_dir / "complete"
        complete_types_path.write_text(render_types_complete(), encoding="utf-8")
        written.append(complete_types_path)

    return written
