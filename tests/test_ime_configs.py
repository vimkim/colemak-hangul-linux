"""Tests for fcitx5/kime config invariants and safe XDG install/uninstall."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from colemak_hangul_linux import fcitx5, kime
from colemak_hangul_linux.installer import install_configs, uninstall_configs


class ImeConfigAndInstallerTests(unittest.TestCase):
    def test_fcitx5_profile_config_and_hangul_invariants(self) -> None:
        profile = fcitx5.render_profile("colemakp")
        self.assertIn("Default Layout=colemak_hangul-colemakp", profile)
        self.assertIn("DefaultIM=keyboard-colemak_hangul-colemakp", profile)
        self.assertIn("Name=keyboard-colemak_hangul-colemakp", profile)
        self.assertIn("Name=hangul\n# Layout\nLayout=us", profile)
        self.assertNotIn("Items/2", profile)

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
        self.assertIn("layout: dubeolsik", default_yaml)
        self.assertIn("word_commit: false", default_yaml)
        self.assertIn("AltR:", default_yaml)
        self.assertIn("Hangul:", default_yaml)
        self.assertNotIn("Esc:", default_yaml)

        esc_yaml = kime.render_config(esc_to_latin=True)
        self.assertIn("Esc:\n      behavior: !Switch Latin", esc_yaml)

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
            self.assertIn(
                "Default Layout=colemak_hangul-colemakp_caps_bksp",
                (cfg_home / "fcitx5" / "profile").read_text(),
            )

            # 3. Uninstall restores original user files and removes managed files
            ures = uninstall_configs(ime="all", config_home=cfg_home, state_home=st_home)
            self.assertEqual(len(ures["restored"]), 2)  # type: ignore[arg-type]
            self.assertEqual((cfg_home / "fcitx5" / "profile").read_text(), "USER PROFILE\n")
            self.assertEqual((cfg_home / "kime" / "config.yaml").read_text(), "user: true\n")
            self.assertFalse((cfg_home / "xkb" / "symbols" / "colemak_hangul").exists())
            self.assertFalse((cfg_home / "fcitx5" / "conf" / "hangul.conf").exists())


if __name__ == "__main__":
    unittest.main()
