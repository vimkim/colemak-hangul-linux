"""kime Korean IME configuration generator."""

from __future__ import annotations

from pathlib import Path

from .xkb import MANAGED_MARKER


def render_config(esc_to_latin: bool = False) -> str:
    """Render ~/.config/kime/config.yaml for XKB colemak_hangul passthrough + Dubeolsik."""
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
    layout: dubeolsik
    word_commit: false
    preedit_johab: Needed
    addons:
      all:
      - ComposeChoseongSsang
      dubeolsik:
      - TreatJongseongAsChoseong
"""


def write_kime_tree(dest_dir: Path, esc_to_latin: bool = False) -> list[Path]:
    """Write kime/config.yaml into dest_dir."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / "config.yaml"
    target.write_text(render_config(esc_to_latin=esc_to_latin), encoding="utf-8")
    return [target]
