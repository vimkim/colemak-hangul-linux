"""Safe XDG installer/uninstaller with backup manifest and rollback."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from . import hangul_xkb_variant_for, resolve_variant
from .fcitx5 import write_fcitx5_tree
from .kime import write_kime_tree
from .spec import ColemakSpec, load_spec
from .xkb import MANAGED_MARKER, write_xkb_tree

VALID_IMES = ("fcitx5", "kime", "both", "xkb-only")
VALID_UNINSTALL_IMES = ("all", "xkb", "fcitx5", "kime")


@dataclass(frozen=True)
class InstallPlan:
    """Resolved target paths and options for installation."""

    variant: str
    ime: str
    ctrl_preserve: bool
    esc_to_latin: bool
    config_home: Path
    state_home: Path


def default_config_home(override: Path | None = None) -> Path:
    """Return XDG_CONFIG_HOME or ~/.config."""
    if override is not None:
        return override
    env = os.environ.get("XDG_CONFIG_HOME")
    return Path(env) if env else Path.home() / ".config"


def default_state_home(override: Path | None = None) -> Path:
    """Return XDG_STATE_HOME or ~/.local/state."""
    if override is not None:
        return override
    env = os.environ.get("XDG_STATE_HOME")
    return Path(env) if env else Path.home() / ".local" / "state"


def _manifest_path(state_home: Path) -> Path:
    return state_home / "colemak-hangul-linux" / "manifest.json"


def _load_manifest(state_home: Path) -> dict[str, object]:
    path = _manifest_path(state_home)
    if not path.exists():
        return {"files": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data.get("files"), dict):
        return {"files": {}}
    return data


def _save_manifest(state_home: Path, data: dict[str, object]) -> None:
    path = _manifest_path(state_home)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _is_managed_file(path: Path) -> bool:
    if not path.exists() or not path.is_file():
        return False
    try:
        head = path.read_text(encoding="utf-8", errors="replace")[:512]
    except OSError:
        return False
    return MANAGED_MARKER in head


def is_fcitx5_running() -> bool:
    """Return True if fcitx5 daemon responds via fcitx5-remote."""
    binary = shutil.which("fcitx5-remote")
    if not binary:
        return False
    proc = subprocess.run([binary, "--check"], capture_output=True, text=True)
    return proc.returncode == 0


def stop_fcitx5_gracefully() -> bool:
    """Ask running fcitx5 to exit cleanly via fcitx5-remote -e."""
    binary = shutil.which("fcitx5-remote")
    if not binary:
        return False
    proc = subprocess.run([binary, "-e"], capture_output=True, text=True)
    return proc.returncode == 0


def _backup_if_needed(
    target: Path,
    component: str,
    config_home: Path,
    state_home: Path,
    timestamp: str,
    manifest_files: dict[str, dict[str, str | None]],
) -> str | None:
    key = str(target)
    if key in manifest_files:
        return manifest_files[key].get("backup")

    backup_str: str | None = None
    if target.exists() and not _is_managed_file(target):
        rel = target.relative_to(config_home)
        backup_path = state_home / "colemak-hangul-linux" / "backups" / timestamp / rel
        backup_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(target, backup_path)
        backup_str = str(backup_path)

    manifest_files[key] = {"component": component, "backup": backup_str}
    return backup_str


def _remove_stale_file(
    target: Path,
    manifest_files: dict[str, dict[str, str | None]],
    dry_run: bool,
) -> tuple[bool, bool]:
    """Remove a previously managed file and restore backup if present. Returns (removed, restored)."""
    key = str(target)
    entry = manifest_files.get(key)
    if entry is None and not _is_managed_file(target):
        return (False, False)

    backup = entry.get("backup") if entry else None
    if dry_run:
        return (True, bool(backup and Path(backup).exists()))

    if backup and Path(backup).exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(backup, target)
        Path(backup).unlink(missing_ok=True)
        manifest_files.pop(key, None)
        return (True, True)

    if target.exists():
        target.unlink()
    manifest_files.pop(key, None)
    return (True, False)


def _cleanup_empty_parents(path: Path, stop_at: Path) -> None:
    cur = path.parent
    while cur != stop_at and cur != cur.parent:
        try:
            cur.rmdir()
        except OSError:
            break
        cur = cur.parent


def _planned_targets(plan: InstallPlan) -> list[tuple[Path, str]]:
    xkb_dir = plan.config_home / "xkb"
    targets: list[tuple[Path, str]] = [
        (xkb_dir / "symbols" / "colemak_hangul", "xkb"),
        (xkb_dir / "rules" / "evdev.xml", "xkb"),
    ]
    if plan.ctrl_preserve:
        targets.extend(
            [
                (xkb_dir / "types" / "colemak_hangul", "xkb"),
                (xkb_dir / "types" / "complete", "xkb"),
            ]
        )
    if plan.ime in ("fcitx5", "both"):
        fdir = plan.config_home / "fcitx5"
        targets.extend(
            [
                (fdir / "profile", "fcitx5"),
                (fdir / "config", "fcitx5"),
                (fdir / "conf" / "hangul.conf", "fcitx5"),
            ]
        )
    if plan.ime in ("kime", "both"):
        kdir = plan.config_home / "kime"
        targets.append((kdir / "config.yaml", "kime"))
        if hangul_xkb_variant_for(plan.variant) is not None:
            targets.append((kdir / "layouts" / "dubeolsik_colemakp.yaml", "kime"))
    return targets


def install_configs(
    *,
    variant: str = "colemakp",
    ime: str = "fcitx5",
    ctrl_preserve: bool = False,
    esc_to_latin: bool = False,
    config_home: Path | None = None,
    state_home: Path | None = None,
    stop_fcitx5: bool = False,
    dry_run: bool = False,
    spec: ColemakSpec | None = None,
) -> dict[str, object]:
    """Install XKB and selected IME configs under XDG_CONFIG_HOME with backup manifest."""
    if ime not in VALID_IMES:
        raise ValueError(f"Unsupported ime {ime!r}; expected one of: {', '.join(VALID_IMES)}")
    canonical_variant = resolve_variant(variant)
    cfg_home = default_config_home(config_home)
    st_home = default_state_home(state_home)
    loaded_spec = spec or load_spec()

    plan = InstallPlan(
        variant=canonical_variant,
        ime=ime,
        ctrl_preserve=ctrl_preserve,
        esc_to_latin=esc_to_latin,
        config_home=cfg_home,
        state_home=st_home,
    )

    warnings: list[str] = []
    fcitx5_was_running = False
    if ime in ("fcitx5", "both") and config_home is None and is_fcitx5_running():
        fcitx5_was_running = True
        if dry_run:
            warnings.append(
                "fcitx5 is currently running; stop it (`fcitx5-remote -e`) or pass --stop-fcitx5 "
                "so fcitx5 does not overwrite profile on exit."
            )
        elif stop_fcitx5:
            if not stop_fcitx5_gracefully():
                warnings.append("Failed to stop fcitx5 cleanly via `fcitx5-remote -e`.")
        else:
            warnings.append(
                "fcitx5 is currently running and may overwrite ~/.config/fcitx5/profile on exit. "
                "Restart fcitx5 only after stopping it cleanly (`fcitx5-remote -e`), or re-run with --stop-fcitx5."
            )

    planned = _planned_targets(plan)
    if dry_run:
        return {
            "dry_run": True,
            "variant": canonical_variant,
            "ime": ime,
            "ctrl_preserve": ctrl_preserve,
            "written": [str(path) for path, _ in planned],
            "backups": [],
            "removed_stale": [],
            "warnings": warnings,
            "fcitx5_stopped": False,
        }

    manifest = _load_manifest(st_home)
    manifest_files: dict[str, dict[str, str | None]] = manifest["files"]  # type: ignore[assignment]
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backups: list[str] = []
    removed_stale: list[str] = []

    for target, component in planned:
        backup = _backup_if_needed(target, component, cfg_home, st_home, timestamp, manifest_files)
        if backup is not None:
            backups.append(backup)

    # Remove stale types/* if switching from --ctrl-preserve back to standard XKB.
    if not ctrl_preserve:
        for stale in (
            cfg_home / "xkb" / "types" / "colemak_hangul",
            cfg_home / "xkb" / "types" / "complete",
        ):
            removed, _ = _remove_stale_file(stale, manifest_files, dry_run=False)
            if removed:
                removed_stale.append(str(stale))
                _cleanup_empty_parents(stale, cfg_home)

    if ime in ("kime", "both") and hangul_xkb_variant_for(canonical_variant) is None:
        stale_kime_layout = cfg_home / "kime" / "layouts" / "dubeolsik_colemakp.yaml"
        removed, _ = _remove_stale_file(stale_kime_layout, manifest_files, dry_run=False)
        if removed:
            removed_stale.append(str(stale_kime_layout))
            _cleanup_empty_parents(stale_kime_layout, cfg_home)

    written_paths: list[Path] = []
    written_paths.extend(write_xkb_tree(cfg_home / "xkb", loaded_spec, ctrl_preserve=ctrl_preserve))
    if ime in ("fcitx5", "both"):
        written_paths.extend(write_fcitx5_tree(cfg_home / "fcitx5", variant=canonical_variant))
    if ime in ("kime", "both"):
        written_paths.extend(
            write_kime_tree(
                cfg_home / "kime",
                esc_to_latin=esc_to_latin,
                variant=canonical_variant,
                spec=loaded_spec,
            )
        )

    _save_manifest(st_home, manifest)
    return {
        "dry_run": False,
        "variant": canonical_variant,
        "ime": ime,
        "ctrl_preserve": ctrl_preserve,
        "written": [str(p) for p in written_paths],
        "backups": sorted(set(backups)),
        "removed_stale": removed_stale,
        "warnings": warnings,
        "fcitx5_stopped": bool(fcitx5_was_running and stop_fcitx5),
    }


def uninstall_configs(
    *,
    ime: str = "all",
    config_home: Path | None = None,
    state_home: Path | None = None,
    dry_run: bool = False,
) -> dict[str, object]:
    """Remove managed colemak-hangul-linux files and restore backed-up user files."""
    if ime not in VALID_UNINSTALL_IMES:
        raise ValueError(
            f"Unsupported uninstall target {ime!r}; expected one of: {', '.join(VALID_UNINSTALL_IMES)}"
        )

    cfg_home = default_config_home(config_home)
    st_home = default_state_home(state_home)
    manifest = _load_manifest(st_home)
    manifest_files: dict[str, dict[str, str | None]] = manifest["files"]  # type: ignore[assignment]

    target_components = {"xkb", "fcitx5", "kime"} if ime == "all" else {ime}
    known_candidates: list[tuple[Path, str]] = [
        (cfg_home / "xkb" / "symbols" / "colemak_hangul", "xkb"),
        (cfg_home / "xkb" / "rules" / "evdev.xml", "xkb"),
        (cfg_home / "xkb" / "types" / "colemak_hangul", "xkb"),
        (cfg_home / "xkb" / "types" / "complete", "xkb"),
        (cfg_home / "fcitx5" / "profile", "fcitx5"),
        (cfg_home / "fcitx5" / "config", "fcitx5"),
        (cfg_home / "fcitx5" / "conf" / "hangul.conf", "fcitx5"),
        (cfg_home / "kime" / "config.yaml", "kime"),
        (cfg_home / "kime" / "layouts" / "dubeolsik_colemakp.yaml", "kime"),
    ]

    candidate_map: dict[str, str] = {str(p): comp for p, comp in known_candidates}
    for path_str, entry in manifest_files.items():
        comp = entry.get("component")
        if comp:
            candidate_map[path_str] = comp

    removed: list[str] = []
    restored: list[str] = []
    for path_str, comp in sorted(candidate_map.items()):
        if comp not in target_components:
            continue
        target = Path(path_str)
        did_remove, did_restore = _remove_stale_file(target, manifest_files, dry_run=dry_run)
        if did_restore:
            restored.append(path_str)
        elif did_remove:
            removed.append(path_str)
        if not dry_run and did_remove:
            _cleanup_empty_parents(target, cfg_home)

    if not dry_run:
        if manifest_files:
            _save_manifest(st_home, manifest)
        else:
            mpath = _manifest_path(st_home)
            mpath.unlink(missing_ok=True)
            _cleanup_empty_parents(mpath, st_home)

    return {
        "dry_run": dry_run,
        "ime": ime,
        "removed": removed,
        "restored": restored,
    }
