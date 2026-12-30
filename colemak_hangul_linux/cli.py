"""Command-line interface for colemak-hangul-linux."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from . import VARIANTS, __version__, resolve_variant
from .doctor import run_doctor
from .fcitx5 import write_fcitx5_tree
from .installer import VALID_IMES, VALID_UNINSTALL_IMES, install_configs, uninstall_configs
from .kime import write_kime_tree
from .spec import load_spec
from .verify import verify_xkb_dir
from .xkb import W3C_TO_XKB, write_xkb_tree


def _cmd_keymap(args: argparse.Namespace) -> int:
    spec = load_spec()
    if args.json:
        payload = [
            {
                "code": key.code,
                "xkb_name": W3C_TO_XKB[key.code][0],
                "evdev_keycode": W3C_TO_XKB[key.code][1],
                "base": key.pair_for(args.profile).base,
                "shift": key.pair_for(args.profile).shift,
                "origin": key.origin,
            }
            for key in spec.keys
        ]
        print(json.dumps(payload, indent=2))
        return 0

    print(f"colemak-hangul-linux keymap (spec v{spec.version}, profile={args.profile}, keys={len(spec.keys)})")
    print(f"{'Code':<14} {'XKB':<8} {'KC':>3}  {'Base':^4} {'Shift':^5}  {'Origin'}")
    print("-" * 54)
    for key in spec.keys:
        xkb_name, kc = W3C_TO_XKB[key.code]
        pair = key.pair_for(args.profile)
        print(f"{key.code:<14} {xkb_name:<8} {kc:>3}  {pair.base:^4} {pair.shift:^5}  {key.origin}")
    return 0


def _cmd_generate(args: argparse.Namespace) -> int:
    spec = load_spec()
    canonical = resolve_variant(args.variant)
    out_dir = Path(args.out)
    written: list[Path] = []
    written.extend(write_xkb_tree(out_dir / "xkb", spec, ctrl_preserve=args.ctrl_preserve))
    if args.ime in ("fcitx5", "both"):
        written.extend(write_fcitx5_tree(out_dir / "fcitx5", variant=canonical))
    if args.ime in ("kime", "both"):
        written.extend(
            write_kime_tree(
                out_dir / "kime",
                esc_to_latin=args.esc_to_latin,
                variant=canonical,
                spec=spec,
            )
        )

    print(
        f"Generated colemak-hangul-linux artifacts (variant={canonical}, ime={args.ime}, "
        f"ctrl_preserve={args.ctrl_preserve}) in {out_dir}:"
    )
    for path in written:
        print(f"  {path}")
    return 0


def _cmd_verify(args: argparse.Namespace) -> int:
    xkb_dir = Path(args.xkb_dir) if args.xkb_dir else None
    results = verify_xkb_dir(xkb_dir, ctrl_preserve=args.ctrl_preserve)
    for res in results:
        xkbcomp_tag = "xkbcomp=ok" if res.xkbcomp_checked else "xkbcomp=skipped"
        print(
            f"OK {res.variant:<19} ctrl_preserve={str(res.ctrl_preserve):<5} "
            f"keys={res.keys_checked}/47 colemak_shortcuts={res.colemak_shortcuts_checked}/17 "
            f"swap_shortcuts={res.swap_shortcuts_checked}/13 {xkbcomp_tag}"
        )
    return 0


def _cmd_install(args: argparse.Namespace) -> int:
    result = install_configs(
        variant=args.variant,
        ime=args.ime,
        ctrl_preserve=args.ctrl_preserve,
        esc_to_latin=args.esc_to_latin,
        config_home=Path(args.config_home) if args.config_home else None,
        state_home=Path(args.state_home) if args.state_home else None,
        stop_fcitx5=args.stop_fcitx5,
        dry_run=args.dry_run,
    )
    prefix = "[DRY-RUN] " if result["dry_run"] else ""
    print(
        f"{prefix}Installed colemak-hangul-linux variant={result['variant']} ime={result['ime']} "
        f"ctrl_preserve={result['ctrl_preserve']}"
    )
    for path in result["written"]:  # type: ignore[attr-defined]
        print(f"  write: {path}")
    for backup in result["backups"]:  # type: ignore[attr-defined]
        print(f"  backup: {backup}")
    for stale in result["removed_stale"]:  # type: ignore[attr-defined]
        print(f"  removed stale: {stale}")
    for warning in result["warnings"]:  # type: ignore[attr-defined]
        print(f"  WARNING: {warning}")
    if result["fcitx5_stopped"]:
        print("  Stopped running fcitx5 cleanly. Start it again with: fcitx5 -d")
    return 0


def _cmd_uninstall(args: argparse.Namespace) -> int:
    result = uninstall_configs(
        ime=args.ime,
        config_home=Path(args.config_home) if args.config_home else None,
        state_home=Path(args.state_home) if args.state_home else None,
        dry_run=args.dry_run,
    )
    prefix = "[DRY-RUN] " if result["dry_run"] else ""
    print(f"{prefix}Uninstalled colemak-hangul-linux target={result['ime']}")
    for path in result["removed"]:  # type: ignore[attr-defined]
        print(f"  removed: {path}")
    for path in result["restored"]:  # type: ignore[attr-defined]
        print(f"  restored: {path}")
    return 0


def _cmd_doctor(args: argparse.Namespace) -> int:
    report = run_doctor(config_home=Path(args.config_home) if args.config_home else None)
    if args.json:
        print(json.dumps(report, indent=2))
        return 0

    print(f"colemak-hangul-linux doctor (v{__version__})")
    print(f"  Session:       {report['session_type']} (desktop={report['desktop']})")
    print(f"  Config home:   {report['config_home']}")
    print(f"  libxkbcommon:  {'ok' if report['libxkbcommon_ok'] else 'MISSING'}")
    print(f"  Installed XKB: {report['installed_xkb']}")
    print("  Tools:")
    for name, val in report["tools"].items():  # type: ignore[union-attr]
        print(f"    {name:<16} {val or 'not found'}")
    print("  Environment:")
    for name, val in report["env_vars"].items():  # type: ignore[union-attr]
        print(f"    {name:<16} {val or '(unset)'}")
    if report["notes"]:
        print("  Notes:")
        for note in report["notes"]:  # type: ignore[attr-defined]
            print(f"    - {note}")
    if report["warnings"]:
        print("  Warnings:")
        for warning in report["warnings"]:  # type: ignore[attr-defined]
            print(f"    ! {warning}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build argument parser for colemak-hangul-linux."""
    parser = argparse.ArgumentParser(
        prog="colemak-hangul-linux",
        description="Linux XKB + fcitx5/kime generator, verifier, and installer for colemakp.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_keymap = sub.add_parser("keymap", help="Print the 47-key SSOT + XKB mapping table")
    p_keymap.add_argument(
        "--profile",
        choices=("colemakp", "colemak", "qwerty"),
        default="colemakp",
        help="Layout profile to display (default: colemakp)",
    )
    p_keymap.add_argument("--json", action="store_true", help="Output JSON instead of table")
    p_keymap.set_defaults(func=_cmd_keymap)

    p_gen = sub.add_parser("generate", help="Generate XKB and IME configs into a directory")
    p_gen.add_argument("--out", required=True, help="Output directory")
    p_gen.add_argument(
        "--variant",
        default="colemakp",
        help=f"Layout variant ({', '.join(VARIANTS)})",
    )
    p_gen.add_argument(
        "--ime",
        choices=("fcitx5", "kime", "both", "xkb-only"),
        default="both",
        help="IME configs to generate (default: both)",
    )
    p_gen.add_argument(
        "--ctrl-preserve",
        action="store_true",
        help="Use custom XKB COLEMAKP_SWAP type to preserve Ctrl+1 / Ctrl+[ (opt-in)",
    )
    p_gen.add_argument(
        "--esc-to-latin",
        action="store_true",
        help="In kime config, also switch Esc back to Latin mode",
    )
    p_gen.set_defaults(func=_cmd_generate)

    p_verify = sub.add_parser("verify", help="Compile and test all 4 XKB variants headlessly")
    p_verify.add_argument("--xkb-dir", help="Optional XKB directory to verify (default: temp dir)")
    p_verify.add_argument(
        "--ctrl-preserve",
        action="store_true",
        help="Verify with custom COLEMAKP_SWAP type enabled",
    )
    p_verify.set_defaults(func=_cmd_verify)

    p_install = sub.add_parser("install", help="Install XKB and IME configs under XDG_CONFIG_HOME")
    p_install.add_argument("--variant", default="colemakp", help="Variant to activate (default: colemakp)")
    p_install.add_argument(
        "--ime",
        choices=VALID_IMES,
        default="fcitx5",
        help="IME backend to configure (default: fcitx5)",
    )
    p_install.add_argument(
        "--ctrl-preserve",
        action="store_true",
        help="Install custom XKB types/complete to preserve Ctrl+1 / Ctrl+[ (opt-in)",
    )
    p_install.add_argument(
        "--esc-to-latin",
        action="store_true",
        help="In kime config, switch Esc back to Latin mode",
    )
    p_install.add_argument("--config-home", help="Override XDG_CONFIG_HOME")
    p_install.add_argument("--state-home", help="Override XDG_STATE_HOME")
    p_install.add_argument(
        "--stop-fcitx5",
        action="store_true",
        help="Gracefully stop running fcitx5 via `fcitx5-remote -e` before writing profile",
    )
    p_install.add_argument("--dry-run", action="store_true", help="Print actions without writing files")
    p_install.set_defaults(func=_cmd_install)

    p_uninstall = sub.add_parser("uninstall", help="Remove managed files and restore backups")
    p_uninstall.add_argument(
        "--ime",
        choices=VALID_UNINSTALL_IMES,
        default="all",
        help="Component to uninstall (default: all)",
    )
    p_uninstall.add_argument("--config-home", help="Override XDG_CONFIG_HOME")
    p_uninstall.add_argument("--state-home", help="Override XDG_STATE_HOME")
    p_uninstall.add_argument("--dry-run", action="store_true", help="Print actions without changing files")
    p_uninstall.set_defaults(func=_cmd_uninstall)

    p_doctor = sub.add_parser("doctor", help="Inspect session, DE, IME, and XKB health")
    p_doctor.add_argument("--config-home", help="Override XDG_CONFIG_HOME")
    p_doctor.add_argument("--json", action="store_true", help="Output JSON")
    p_doctor.set_defaults(func=_cmd_doctor)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))
