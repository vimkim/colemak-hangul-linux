"""Headless XKB compilation and behavioral tests via libxkbcommon and xkbcomp."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from colemak_hangul_linux.spec import load_spec
from colemak_hangul_linux.verify import verify_xkb_dir
from colemak_hangul_linux.xkb import render_evdev_xml, render_full_keymap, render_symbols, write_xkb_tree


class XkbTests(unittest.TestCase):
    def setUp(self) -> None:
        self.spec = load_spec()

    def test_standard_xkb_is_default_and_writes_no_types_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            xkb_dir = Path(tmp) / "xkb"
            written = write_xkb_tree(xkb_dir, self.spec)
            rel_paths = sorted(p.relative_to(xkb_dir).as_posix() for p in written)
            self.assertEqual(rel_paths, ["rules/evdev.xml", "symbols/colemak_hangul"])
            self.assertFalse((xkb_dir / "types").exists())

            results = verify_xkb_dir(xkb_dir, ctrl_preserve=False, spec=self.spec)
            self.assertEqual(len(results), 6)
            for res in results:
                self.assertFalse(res.ctrl_preserve)
                self.assertEqual(res.keys_checked, 47)
                self.assertEqual(res.colemak_shortcuts_checked, 17)
                self.assertEqual(res.swap_shortcuts_checked, 13)

    def test_opt_in_ctrl_preserve_writes_types_and_preserves_chords(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            xkb_dir = Path(tmp) / "xkb"
            written = write_xkb_tree(xkb_dir, self.spec, ctrl_preserve=True)
            rel_paths = sorted(p.relative_to(xkb_dir).as_posix() for p in written)
            self.assertEqual(
                rel_paths,
                [
                    "rules/evdev.xml",
                    "symbols/colemak_hangul",
                    "types/colemak_hangul",
                    "types/complete",
                ],
            )
            complete_txt = (xkb_dir / "types" / "complete").read_text(encoding="utf-8")
            self.assertNotIn('include "complete"', complete_txt)
            self.assertIn('include "colemak_hangul"', complete_txt)

            results = verify_xkb_dir(xkb_dir, ctrl_preserve=True, spec=self.spec)
            self.assertEqual(len(results), 6)
            for res in results:
                self.assertTrue(res.ctrl_preserve)
                self.assertEqual(res.keys_checked, 47)
                self.assertEqual(res.colemak_shortcuts_checked, 17)
                self.assertEqual(res.swap_shortcuts_checked, 13)

    def test_symbols_never_include_colemak_or_altgr_or_invalid_modifier_map(self) -> None:
        symbols = render_symbols(self.spec, ctrl_preserve=False)
        self.assertNotIn("us(colemak)", symbols)
        self.assertNotIn("ralt_switch", symbols)
        self.assertNotIn("ISO_Level3_Shift", symbols)
        self.assertNotIn("modifier_map None", symbols)
        self.assertIn('include "us(basic)"', symbols)
        self.assertIn("LockMods(modifiers=Lock)", symbols)
        self.assertIn('xkb_symbols "hangul_colemakp"', symbols)
        self.assertIn('xkb_symbols "hangul_colemakp_caps_bksp"', symbols)

        xml = render_evdev_xml()
        self.assertIn("<name>hangul_colemakp</name>", xml)
        self.assertIn("<name>hangul_colemakp_caps_bksp</name>", xml)
        self.assertIn("colemak_hangul(hangul_colemakp)", render_full_keymap("hangul_colemakp"))


if __name__ == "__main__":
    unittest.main()
