"""fcitx5 + fcitx5-hangul configuration generator."""

from __future__ import annotations

from pathlib import Path

from . import hangul_xkb_variant_for, resolve_variant
from .xkb import MANAGED_MARKER


def render_profile(variant: str = "colemakp") -> str:
    """Render ~/.config/fcitx5/profile keeping OS XKB on colemak_hangul and matching Hangul base layout."""
    canonical = resolve_variant(variant)
    layout_id = f"colemak_hangul-{canonical}"
    hangul_variant = hangul_xkb_variant_for(canonical)
    hangul_layout = f"colemak_hangul-{hangul_variant}" if hangul_variant else "us"
    return f"""# {MANAGED_MARKER}
[Groups/0]
# Group Name
Name=Default
# Layout
Default Layout={layout_id}
# Default Input Method
DefaultIM=keyboard-{layout_id}

[Groups/0/Items/0]
# Name
Name=keyboard-{layout_id}
# Layout
Layout=

[Groups/0/Items/1]
# Name
Name=hangul
# Layout
Layout={hangul_layout}

[GroupOrder]
0=Default
"""


def render_config() -> str:
    """Render ~/.config/fcitx5/config with Hangul-only trigger and no bare Shift trigger."""
    return f"""# {MANAGED_MARKER}
[Hotkey]
EnumerateWithTriggerKeys=True
ActivateKeys=
DeactivateKeys=
EnumerateForwardKeys=
EnumerateBackwardKeys=
EnumerateSkipFirst=False
EnumerateGroupBackwardKeys=
PrevCandidate=
NextCandidate=
ModifierOnlyKeyTimeout=250

[Hotkey/TriggerKeys]
0=Hangul

[Hotkey/AltTriggerKeys]

[Hotkey/EnumerateGroupForwardKeys]
0=Control+Alt+KP_Add

[Hotkey/PrevPage]
0=Up

[Hotkey/NextPage]
0=Down

[Hotkey/TogglePreedit]
0=Control+Alt+P

[Behavior]
ActiveByDefault=False
resetStateWhenFocusIn=No
ShareInputState=No
PreeditEnabledByDefault=True
ShowInputMethodInformation=False
showInputMethodInformationWhenFocusIn=True
CompactInputMethodInformation=True
ShowFirstInputMethodInformation=False
DefaultPageSize=10
OverrideXkbOption=False
CustomXkbOption=
EnabledAddons=
DisabledAddons=
PreloadInputMethod=True
AllowInputMethodForPassword=False
ShowPreeditForPassword=False
AutoSavePeriod=32
"""


def render_hangul_conf() -> str:
    """Render ~/.config/fcitx5/conf/hangul.conf with WordCommit=False."""
    return f"""# {MANAGED_MARKER}
Keyboard=Dubeolsik
HanjaMode=False
AutoReorder=True
WordCommit=False
NonUSKeyboard=False
"""


def write_fcitx5_tree(dest_dir: Path, variant: str = "colemakp") -> list[Path]:
    """Write fcitx5 profile, config, and conf/hangul.conf into dest_dir."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    conf_dir = dest_dir / "conf"
    conf_dir.mkdir(parents=True, exist_ok=True)

    files = {
        dest_dir / "profile": render_profile(variant),
        dest_dir / "config": render_config(),
        conf_dir / "hangul.conf": render_hangul_conf(),
    }
    written: list[Path] = []
    for path, content in files.items():
        path.write_text(content, encoding="utf-8")
        written.append(path)
    return written
