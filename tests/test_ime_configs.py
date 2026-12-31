"""Tests for fcitx5/kime config invariants and safe XDG install/uninstall."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from colemak_hangul_linux import doctor, fcitx5, kime
from colemak_hangul_linux.installer import install_configs, uninstall_configs


class ImeConfigAndInstallerTests(unittest.TestCase):
    def test_fcitx5_profile_config_and_hangul_invariants(self) -> None:
        profile = fcitx5.render_profile("colemakp")
        self.assertIn("Default Layout=colemak_hangul-colemakp", profile)
        self.assertIn("DefaultIM=keyboard-colemak_hangul-colemakp", profile)
        self.assertIn("Name=keyboard-colemak_hangul-colemakp", profile)
        self.assertIn("Name=hangul\n# Layout\nLayout=colemak_hangul-hangul_colemakp", profile)
        self.assertNotIn("Items/2", profile)

        profile_caps = fcitx5.render_profile("colemakp_caps_bksp")
        self.assertIn("Name=hangul\n# Layout\nLayout=colemak_hangul-hangul_colemakp_caps_bksp", profile_caps)

        profile_colemak = fcitx5.render_profile("colemak")
        self.assertIn("Name=hangul\n# Layout\nLayout=us", profile_colemak)

        cfg = fcitx5.render_config()
        self.assertIn("[Hotkey/TriggerKeys]\n0=Hangul", cfg)
        self.assertIn("[Hotkey/AltTriggerKeys]\n\n", cfg)
        self.assertIn("OverrideXkbOption=False", cfg)

        hangul_conf = fcitx5.render_hangul_conf()
        self.assertIn("Keyboard=Dubeolsik", hangul_conf)
        self.assertIn("WordCommit=False", hangul_conf)

    def test_kime_config_invariants(self) -> None:
        default_yaml = kime.render_config(esc_to_latin=False)
        self.assertIn("preferred_direct: true", default_yaml)
        self.assertIn("layout: dubeolsik_colemakp", default_yaml)
        self.assertIn("dubeolsik_colemakp:\n      - TreatJongseongAsChoseong", default_yaml)
        self.assertIn("word_commit: false", default_yaml)
        self.assertIn("AltR:", default_yaml)
        self.assertIn("M-AltR:", default_yaml)
        self.assertIn("Hangul:", default_yaml)
        self.assertNotIn("Esc:", default_yaml)

        colemak_yaml = kime.render_config(esc_to_latin=False, variant="colemak")
        self.assertIn("layout: dubeolsik\n", colemak_yaml)
        self.assertIn("dubeolsik:\n      - TreatJongseongAsChoseong", colemak_yaml)

        esc_yaml = kime.render_config(esc_to_latin=True)
        self.assertIn("Esc:\n      behavior: !Switch Latin", esc_yaml)

        layout_yaml = kime.render_dubeolsik_colemakp_layout()
        self.assertIn("Grave: '~'", layout_yaml)
        self.assertIn("S-Grave: '`'", layout_yaml)
        self.assertIn("1: '!'", layout_yaml)
        self.assertIn("S-1: '1'", layout_yaml)
        self.assertIn("0: ')'", layout_yaml)
        self.assertIn("S-0: '0'", layout_yaml)
        self.assertIn("OpenBracket: '{'", layout_yaml)
        self.assertIn("S-OpenBracket: '['", layout_yaml)
        self.assertIn("CloseBracket: '}'", layout_yaml)
        self.assertIn("S-CloseBracket: ']'", layout_yaml)
        self.assertIn("SemiColon: ';'", layout_yaml)
        self.assertIn("Quote: ''''", layout_yaml)

        with tempfile.TemporaryDirectory() as tmp:
            written = kime.write_kime_tree(Path(tmp), variant="colemakp")
            names = sorted(p.relative_to(tmp).as_posix() for p in written)
            self.assertEqual(names, ["config.yaml", "layouts/dubeolsik_colemakp.yaml"])
            written_cmk = kime.write_kime_tree(Path(tmp) / "cmk", variant="colemak")
            names_cmk = sorted(p.relative_to(Path(tmp) / "cmk").as_posix() for p in written_cmk)
            self.assertEqual(names_cmk, ["config.yaml"])

    def test_install_backup_upgrade_and_uninstall_restore(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_home = Path(tmp) / "config"
            st_home = Path(tmp) / "state"

            # Seed pre-existing user files
            (cfg_home / "fcitx5").mkdir(parents=True)
            (cfg_home / "fcitx5" / "profile").write_text("USER PROFILE\n", encoding="utf-8")
            (cfg_home / "kime").mkdir(parents=True)
            (cfg_home / "kime" / "config.yaml").write_text("user: true\n", encoding="utf-8")

            # 1. Install opt-in ctrl_preserve first
            res1 = install_configs(
                variant="colemakp",
                ime="both",
                ctrl_preserve=True,
                config_home=cfg_home,
                state_home=st_home,
            )
            self.assertFalse(res1["dry_run"])
            self.assertEqual(len(res1["backups"]), 2)  # type: ignore[arg-type]
            self.assertTrue((cfg_home / "xkb" / "types" / "complete").exists())
            self.assertTrue((cfg_home / "xkb" / "types" / "colemak_hangul").exists())
            self.assertTrue((cfg_home / "kime" / "layouts" / "dubeolsik_colemakp.yaml").exists())
            self.assertIn("Default Layout=colemak_hangul-colemakp", (cfg_home / "fcitx5" / "profile").read_text())

            # 2. Switch back to default standard XKB: stale types/* must be removed cleanly
            res2 = install_configs(
                variant="colemakp_caps_bksp",
                ime="both",
                ctrl_preserve=False,
                config_home=cfg_home,
                state_home=st_home,
            )
            self.assertEqual(len(res2["removed_stale"]), 2)  # type: ignore[arg-type]
            self.assertFalse((cfg_home / "xkb" / "types" / "complete").exists())
            self.assertFalse((cfg_home / "xkb" / "types" / "colemak_hangul").exists())
            self.assertTrue((cfg_home / "kime" / "layouts" / "dubeolsik_colemakp.yaml").exists())
            self.assertIn(
                "Default Layout=colemak_hangul-colemakp_caps_bksp",
                (cfg_home / "fcitx5" / "profile").read_text(),
            )

            # 3. Switch to non-p colemak: stale dubeolsik_colemakp.yaml must be removed
            res3 = install_configs(
                variant="colemak",
                ime="both",
                ctrl_preserve=False,
                config_home=cfg_home,
                state_home=st_home,
            )
            self.assertEqual(len(res3["removed_stale"]), 1)  # type: ignore[arg-type]
            self.assertFalse((cfg_home / "kime" / "layouts" / "dubeolsik_colemakp.yaml").exists())

            # 4. Re-install colemakp then uninstall restores original user files and removes managed files
            install_configs(
                variant="colemakp",
                ime="both",
                ctrl_preserve=False,
                config_home=cfg_home,
                state_home=st_home,
            )
            ures = uninstall_configs(ime="all", config_home=cfg_home, state_home=st_home)
            self.assertEqual(len(ures["restored"]), 2)  # type: ignore[arg-type]
            self.assertEqual((cfg_home / "fcitx5" / "profile").read_text(), "USER PROFILE\n")
            self.assertEqual((cfg_home / "kime" / "config.yaml").read_text(), "user: true\n")
            self.assertFalse((cfg_home / "xkb" / "symbols" / "colemak_hangul").exists())
            self.assertFalse((cfg_home / "fcitx5" / "conf" / "hangul.conf").exists())
            self.assertFalse((cfg_home / "kime" / "layouts" / "dubeolsik_colemakp.yaml").exists())

    def test_doctor_kde_note_respects_kime_vs_fcitx5(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_home = Path(tmp)
            with mock.patch.dict(
                os.environ,
                {"XDG_SESSION_TYPE": "wayland", "XDG_CURRENT_DESKTOP": "KDE"},
                clear=True,
            ), mock.patch.object(
                doctor,
                "_cmd_version",
                side_effect=lambda name: "kime 3.2.0" if name == "kime" else None,
            ), mock.patch.object(
                doctor.shutil,
                "which",
                side_effect=lambda name: "/usr/bin/kime" if name == "kime" else None,
            ):
                report_kime = doctor.run_doctor(config_home=cfg_home)
            self.assertIn("KDE Plasma (kime):", "\n".join(report_kime["notes"]))  # type: ignore[arg-type]
            self.assertNotIn("select Fcitx 5", "\n".join(report_kime["notes"]))  # type: ignore[arg-type]

            with mock.patch.dict(
                os.environ,
                {"XDG_SESSION_TYPE": "wayland", "XDG_CURRENT_DESKTOP": "KDE"},
                clear=True,
            ), mock.patch.object(
                doctor,
                "_cmd_version",
                side_effect=lambda name: "5.1.12" if name == "fcitx5" else None,
            ), mock.patch.object(
                doctor.shutil,
                "which",
                side_effect=lambda name: "/usr/bin/fcitx5" if name == "fcitx5" else None,
            ):
                report_fcitx = doctor.run_doctor(config_home=cfg_home)
            self.assertIn("select Fcitx 5", "\n".join(report_fcitx["notes"]))  # type: ignore[arg-type]
            self.assertNotIn("KDE Plasma (kime):", "\n".join(report_fcitx["notes"]))  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
