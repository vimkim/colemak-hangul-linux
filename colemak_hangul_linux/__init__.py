"""Colemak Hangul Linux: Linux XKB + fcitx5/kime generator and installer for colemakp."""

from __future__ import annotations

__version__ = "0.1.0"

VARIANTS: tuple[str, ...] = (
    "colemakp",
    "colemak",
    "colemakp_caps_bksp",
    "colemak_caps_bksp",
)

VARIANT_ALIASES: dict[str, str] = {
    "colemakp": "colemakp",
    "colemak": "colemak",
    "colemakp_caps_bksp": "colemakp_caps_bksp",
    "colemak_caps_bksp": "colemak_caps_bksp",
    "colemakp-capslock-unmapped": "colemakp",
    "colemak-capslock-unmapped": "colemak",
    "colemakp-capslock-to-backspace": "colemakp_caps_bksp",
    "colemak-capslock-to-backspace": "colemak_caps_bksp",
}

VARIANT_METADATA: dict[str, dict[str, object]] = {
    "colemakp": {
        "profile": "colemakp",
        "capslock_as_backspace": False,
        "xkb_description": "English (Colemakp Hangul)",
        "short_label": "Colemakp Hangul",
    },
    "colemak": {
        "profile": "colemak",
        "capslock_as_backspace": False,
        "xkb_description": "English (Colemak Hangul)",
        "short_label": "Colemak Hangul",
    },
    "colemakp_caps_bksp": {
        "profile": "colemakp",
        "capslock_as_backspace": True,
        "xkb_description": "English (Colemakp Hangul, Caps->Bksp)",
        "short_label": "Colemakp Hangul (Caps->Bksp)",
    },
    "colemak_caps_bksp": {
        "profile": "colemak",
        "capslock_as_backspace": True,
        "xkb_description": "English (Colemak Hangul, Caps->Bksp)",
        "short_label": "Colemak Hangul (Caps->Bksp)",
    },
}

HANGUL_XKB_VARIANTS: tuple[str, ...] = (
    "hangul_colemakp",
    "hangul_colemakp_caps_bksp",
)

HANGUL_XKB_METADATA: dict[str, dict[str, object]] = {
    "hangul_colemakp": {
        "profile": "colemakp",
        "capslock_as_backspace": False,
        "xkb_description": "Korean Hangul Base (Colemakp 13-key swaps)",
        "short_label": "ko",
    },
    "hangul_colemakp_caps_bksp": {
        "profile": "colemakp",
        "capslock_as_backspace": True,
        "xkb_description": "Korean Hangul Base (Colemakp 13-key swaps, Caps->Bksp)",
        "short_label": "ko",
    },
}


def hangul_xkb_variant_for(variant: str) -> str | None:
    """Return the matching colemakp Hangul base XKB variant, or None for non-p Colemak."""
    canonical = resolve_variant(variant)
    if canonical == "colemakp":
        return "hangul_colemakp"
    if canonical == "colemakp_caps_bksp":
        return "hangul_colemakp_caps_bksp"
    return None


def resolve_variant(name: str) -> str:
    """Resolve a canonical variant name or colemak-hangul-win alias."""
    canonical = VARIANT_ALIASES.get(name)
    if canonical is None:
        valid = ", ".join(VARIANTS)
        raise ValueError(f"Unknown variant {name!r}; expected one of: {valid}")
    return canonical
