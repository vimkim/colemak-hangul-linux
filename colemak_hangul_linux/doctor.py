"""Environment diagnostics for colemak-hangul-linux (KDE Plasma, GNOME, Hyprland, fcitx5, kime)."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

from .installer import default_config_home
from .verify import load_libxkbcommon, verify_xkb_dir


def _cmd_version(binary: str, args: list[str] | None = None) -> str | None:
    path = shutil.which(binary)
    if not path:
        return None
    proc = subprocess.run([path, *(args or ["--version"])], capture_output=True, text=True)
    text = (proc.stdout or proc.stderr or "").strip()
    return text.splitlines()[0] if text else "installed"


def _parse_semver(text: str | None) -> tuple[int, int, int] | None:
    if not text:
        return None
    match = re.search(r"(\d+)\.(\d+)\.(\d+)", text)
    if not match:
        return None
    return tuple(int(part) for part in match.groups())  # type: ignore[return-value]


def _audit_fcitx5_files(fcitx_dir: Path) -> list[str]:
    issues: list[str] = []
    config_path = fcitx_dir / "config"
    if config_path.exists():
        content = config_path.read_text(encoding="utf-8", errors="replace")
        in_alt_trigger = False
        for raw_line in content.splitlines():
            line = raw_line.strip()
            if line.startswith("["):
                in_alt_trigger = line == "[Hotkey/AltTriggerKeys]"
                continue
            if in_alt_trigger and line and not line.startswith("#") and "Shift" in line:
                issues.append(
                    "~/.config/fcitx5/config has Shift in [Hotkey/AltTriggerKeys], "
                    "which can break twin-jamo Hangul composition (e.g. 살아ㅆ)."
                )
                break

    hangul_conf = fcitx_dir / "conf" / "hangul.conf"
    if hangul_conf.exists():
        content = hangul_conf.read_text(encoding="utf-8", errors="replace")
        if re.search(r"^WordCommit\s*=\s*True\b", content, re.MULTILINE | re.IGNORECASE):
            issues.append(
                "~/.config/fcitx5/conf/hangul.conf has WordCommit=True; "
                "WordCommit=False is recommended to avoid toolkit preedit drops."
            )
    return issues


def run_doctor(config_home: Path | None = None) -> dict[str, object]:
    """Collect Linux session, IME, XKB, and anti-bug audit diagnostics."""
    cfg_home = default_config_home(config_home)
    session_type = os.environ.get("XDG_SESSION_TYPE", "") or "unset"
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "") or "unset"

    fcitx5_ver = _cmd_version("fcitx5")
    tools = {
        "uv": _cmd_version("uv"),
        "fcitx5": fcitx5_ver,
        "fcitx5-remote": "installed" if shutil.which("fcitx5-remote") else None,
        "kime": _cmd_version("kime") or ("installed" if shutil.which("kime-xim") else None),
        "xkbcomp": "installed" if shutil.which("xkbcomp") else None,
        "setxkbmap": "installed" if shutil.which("setxkbmap") else None,
    }

    try:
        load_libxkbcommon()
        libxkbcommon_ok = True
    except RuntimeError as exc:
        libxkbcommon_ok = False
        tools["libxkbcommon_error"] = str(exc)

    env_vars = {
        "GTK_IM_MODULE": os.environ.get("GTK_IM_MODULE"),
        "QT_IM_MODULE": os.environ.get("QT_IM_MODULE"),
        "XMODIFIERS": os.environ.get("XMODIFIERS"),
    }

    warnings: list[str] = []
    notes: list[str] = []

    parsed_fcitx5 = _parse_semver(fcitx5_ver)
    if parsed_fcitx5 is not None and parsed_fcitx5 < (5, 1, 12):
        warnings.append(
            f"Detected fcitx5 {fcitx5_ver} (< 5.1.12); older versions can mishandle Alt+key "
            "under customXkbState (fcitx5-hangul#19). Upgrade fcitx5 if Alt shortcuts fail in Hangul mode."
        )

    if "gnome" in desktop.lower() and session_type.lower() == "wayland" and tools["kime"]:
        warnings.append(
            "GNOME Wayland (Mutter) does not implement zwp_input_method_v2; use fcitx5 instead of kime-wayland."
        )

    if "kde" in desktop.lower() or "plasma" in desktop.lower():
        kime_active = (
            (bool(tools["kime"]) and not bool(tools["fcitx5"]))
            or env_vars["GTK_IM_MODULE"] == "kime"
            or env_vars["QT_IM_MODULE"] == "kime"
        )
        if kime_active:
            notes.append(
                "KDE Plasma (kime): select kime in System Settings -> Keyboard -> Virtual Keyboard and verify with `kime-check`."
            )
        else:
            notes.append(
                "KDE Plasma: select Fcitx 5 in System Settings -> Keyboard -> Virtual Keyboard (and avoid setting GTK_IM_MODULE/QT_IM_MODULE globally on Plasma Wayland unless needed for XWayland/Electron)."
            )
    elif "gnome" in desktop.lower():
        notes.append(
            "GNOME Wayland: add the colemak_hangul layout in GNOME Settings or use fcitx5 as the active IM."
        )
    elif "hyprland" in desktop.lower():
        notes.append(
            "Hyprland: set `input { kb_layout = colemak_hangul; kb_variant = colemakp }` in hyprland.conf and start `exec-once = fcitx5 -d` (or `kime`)."
        )

    xkb_symbols = cfg_home / "xkb" / "symbols" / "colemak_hangul"
    xkb_live_status = "not_installed"
    if xkb_symbols.exists():
        ctrl_preserve = (cfg_home / "xkb" / "types" / "colemak_hangul").exists()
        try:
            verify_xkb_dir(cfg_home / "xkb", ctrl_preserve=ctrl_preserve)
            xkb_live_status = f"ok (ctrl_preserve={ctrl_preserve})"
        except Exception as exc:  # noqa: BLE001
            xkb_live_status = f"error: {exc}"
            warnings.append(f"Installed XKB tree failed verification: {exc}")

    warnings.extend(_audit_fcitx5_files(cfg_home / "fcitx5"))

    return {
        "session_type": session_type,
        "desktop": desktop,
        "config_home": str(cfg_home),
        "libxkbcommon_ok": libxkbcommon_ok,
        "tools": tools,
        "env_vars": env_vars,
        "installed_xkb": xkb_live_status,
        "warnings": warnings,
        "notes": notes,
    }
