"""Subprocess CLI integration tests for bin/colemak-hangul-linux."""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "bin" / "colemak-hangul-linux"


class CliTests(unittest.TestCase):
    def _run(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [str(BIN), *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        )

    def test_keymap_json(self) -> None:
        proc = self._run("keymap", "--profile", "colemakp", "--json")
        rows = json.loads(proc.stdout)
        self.assertEqual(len(rows), 47)
        by_code = {r["code"]: r for r in rows}
        self.assertEqual(by_code["Digit1"]["base"], "!")
        self.assertEqual(by_code["Digit1"]["shift"], "1")
        self.assertEqual(by_code["KeyF"]["base"], "t")
        self.assertEqual(by_code["BracketLeft"]["base"], "{")

    def test_generate_and_verify(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "out"
            self._run("generate", "--out", str(out_dir), "--variant", "colemakp", "--ime", "both")
            self.assertTrue((out_dir / "xkb" / "symbols" / "colemak_hangul").exists())
            self.assertFalse((out_dir / "xkb" / "types").exists())
            self.assertTrue((out_dir / "fcitx5" / "profile").exists())
            self.assertTrue((out_dir / "kime" / "config.yaml").exists())
            self.assertTrue((out_dir / "kime" / "layouts" / "dubeolsik_colemakp.yaml").exists())

            verify_proc = self._run("verify", "--xkb-dir", str(out_dir / "xkb"))
            self.assertIn("OK colemakp", verify_proc.stdout)

    def test_verify_ctrl_preserve_flag(self) -> None:
        proc = self._run("verify", "--ctrl-preserve")
        self.assertIn("ctrl_preserve=True", proc.stdout)

    def test_install_dry_run_install_uninstall_and_doctor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "cfg"
            st = Path(tmp) / "state"

            dry = self._run(
                "install", "--ime", "both", "--config-home", str(cfg), "--state-home", str(st), "--dry-run"
            )
            self.assertIn("[DRY-RUN]", dry.stdout)
            self.assertFalse(cfg.exists())

            self._run("install", "--ime", "both", "--config-home", str(cfg), "--state-home", str(st))
            doc = self._run("doctor", "--config-home", str(cfg), "--json")
            report = json.loads(doc.stdout)
            self.assertEqual(report["installed_xkb"], "ok (ctrl_preserve=False)")
            self.assertEqual(report["warnings"], [])

            self._run("uninstall", "--ime", "all", "--config-home", str(cfg), "--state-home", str(st))
            self.assertFalse((cfg / "xkb" / "symbols" / "colemak_hangul").exists())


if __name__ == "__main__":
    unittest.main()
