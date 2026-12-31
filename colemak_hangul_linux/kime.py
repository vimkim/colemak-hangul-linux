"""kime Korean IME configuration generator."""

from __future__ import annotations

from pathlib import Path

from . import hangul_xkb_variant_for
from .spec import ColemakSpec, load_spec
from .xkb import MANAGED_MARKER

# Mapping from W3C code for the 13 colemakp_swap keys to kime layout YAML key names.
_KIME_SWAP_KEYS: dict[str, str] = {
    "Backquote": "Grave",
    "Digit1": "1",
    "Digit2": "2",
    "Digit3": "3",
    "Digit4": "4",
    "Digit5": "5",
    "Digit6": "6",
    "Digit7": "7",
    "Digit8": "8",
    "Digit9": "9",
    "Digit0": "0",
    "BracketLeft": "OpenBracket",
    "BracketRight": "CloseBracket",
}


def _yaml_single_quote(ch: str) -> str:
    return "'" + ch.replace("'", "''") + "'"


def render_dubeolsik_colemakp_layout(spec: ColemakSpec | None = None) -> str:
    """Render kime layouts/dubeolsik_colemakp.yaml with KS X 5002 jamo and 13 colemakp Shift swaps."""
    loaded_spec = spec or load_spec()
    swap_lines: list[str] = []
    for key in loaded_spec.keys:
        if key.origin != "colemakp_swap":
            continue
        kime_name = _KIME_SWAP_KEYS[key.code]
        pair = key.pair_for("colemakp")
        swap_lines.append(f"{kime_name}: {_yaml_single_quote(pair.base)}")
        swap_lines.append(f"S-{kime_name}: {_yaml_single_quote(pair.shift)}")

    return (
        f"# {MANAGED_MARKER}\n"
        "# KS X 5002 Dubeolsik with the 13 colemakp_swap keys (`1234567890 and [ ]) inverted.\n"
        "Q: ㅂ$ㅂ\n"
        "S-Q: ㅃ\n"
        "W: ㅈ$ㅈ\n"
        "S-W: ㅉ\n"
        "E: ㄷ$ㄷ\n"
        "S-E: ㄸ\n"
        "R: ㄱ$ㄱ\n"
        "S-R: ㄲ$ㄲ\n"
        "T: ㅅ$ㅅ\n"
        "S-T: ㅆ$ㅆ\n"
        "Y: ㅛ\n"
        "S-Y: ㅛ\n"
        "U: ㅕ\n"
        "S-U: ㅕ\n"
        "I: ㅑ\n"
        "S-I: ㅑ\n"
        "O: ㅐ\n"
        "S-O: ㅒ\n"
        "P: ㅔ\n"
        "S-P: ㅖ\n"
        "A: ㅁ$ㅁ\n"
        "S-A: ㅁ$ㅁ\n"
        "S: ㄴ$ㄴ\n"
        "S-S: ㄴ$ㄴ\n"
        "D: ㅇ$ㅇ\n"
        "S-D: ㅇ$ㅇ\n"
        "F: ㄹ$ㄹ\n"
        "S-F: ㄹ$ㄹ\n"
        "G: ㅎ$ㅎ\n"
        "S-G: ㅎ$ㅎ\n"
        "H: ㅗ\n"
        "S-H: ㅗ\n"
        "J: ㅓ\n"
        "S-J: ㅓ\n"
        "K: ㅏ\n"
        "S-K: ㅏ\n"
        "L: ㅣ\n"
        "S-L: ㅣ\n"
        "Z: ㅋ$ㅋ\n"
        "S-Z: ㅋ$ㅋ\n"
        "X: ㅌ$ㅌ\n"
        "S-X: ㅌ$ㅌ\n"
        "C: ㅊ$ㅊ\n"
        "S-C: ㅊ$ㅊ\n"
        "V: ㅍ$ㅍ\n"
        "S-V: ㅍ$ㅍ\n"
        "B: ㅠ\n"
        "S-B: ㅠ\n"
        "N: ㅜ\n"
        "S-N: ㅜ\n"
        "M: ㅡ\n"
        "S-M: ㅡ\n\n"
        + "\n".join(swap_lines)
        + "\n\n"
        "Minus: '-'\n"
        "S-Minus: '_'\n"
        "Equal: '='\n"
        "S-Equal: '+'\n"
        "Backslash: '\\'\n"
        "S-Backslash: '|'\n"
        "SemiColon: ';'\n"
        "S-SemiColon: ':'\n"
        "Quote: ''''\n"
        "S-Quote: '\"'\n"
        "Comma: ','\n"
        "S-Comma: '<'\n"
        "Period: '.'\n"
        "S-Period: '>'\n"
        "Slash: '/'\n"
        "S-Slash: '?'\n"
    )


def render_config(esc_to_latin: bool = False, variant: str = "colemakp") -> str:
    """Render ~/.config/kime/config.yaml for XKB colemak_hangul passthrough + Dubeolsik."""
    use_colemakp = hangul_xkb_variant_for(variant) is not None
    hangul_layout = "dubeolsik_colemakp" if use_colemakp else "dubeolsik"
    esc_block = ""
    if esc_to_latin:
        esc_block = """    Esc:
      behavior: !Switch Latin
      result: Bypass
"""
    return f"""# {MANAGED_MARKER}
# Requires OS/compositor XKB layout set to colemak_hangul (<RALT> mapped to Hangul).
# Note: kime-wayland uses zwp_input_method_v2 and is not supported natively on GNOME Mutter.
daemon:
  modules:
  - Xim
  - Wayland
  - Indicator
indicator:
  icon_color: Black
log:
  global_level: WARN
engine:
  translation_layer: null
  default_category: Latin
  global_category_state: false
  global_hotkeys:
    AltR:
      behavior: !Toggle
      - Hangul
      - Latin
      result: Consume
    M-AltR:
      behavior: !Toggle
      - Hangul
      - Latin
      result: Consume
    Hangul:
      behavior: !Toggle
      - Hangul
      - Latin
      result: Consume
{esc_block}  category_hotkeys:
    Hangul:
      ControlR:
        behavior: !Mode Hanja
        result: Consume
      HangulHanja:
        behavior: !Mode Hanja
        result: Consume
      F9:
        behavior: !Mode Hanja
        result: ConsumeIfProcessed
  mode_hotkeys:
    Hanja:
      Enter:
        behavior: Commit
        result: ConsumeIfProcessed
      Tab:
        behavior: Commit
        result: ConsumeIfProcessed
  latin:
    layout: Qwerty
    preferred_direct: true
  hangul:
    layout: {hangul_layout}
    word_commit: false
    preedit_johab: Needed
    addons:
      all:
      - ComposeChoseongSsang
      {hangul_layout}:
      - TreatJongseongAsChoseong
"""


def write_kime_tree(
    dest_dir: Path,
    esc_to_latin: bool = False,
    variant: str = "colemakp",
    spec: ColemakSpec | None = None,
) -> list[Path]:
    """Write kime/config.yaml (and layouts/dubeolsik_colemakp.yaml for colemakp) into dest_dir."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    target = dest_dir / "config.yaml"
    target.write_text(render_config(esc_to_latin=esc_to_latin, variant=variant), encoding="utf-8")
    written.append(target)

    if hangul_xkb_variant_for(variant) is not None:
        layout_path = dest_dir / "layouts" / "dubeolsik_colemakp.yaml"
        layout_path.parent.mkdir(parents=True, exist_ok=True)
        layout_path.write_text(render_dubeolsik_colemakp_layout(spec=spec), encoding="utf-8")
        written.append(layout_path)
    return written
