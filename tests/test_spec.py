"""Tests for vendored spec/colemakp.json and W3C->XKB mappings."""

from __future__ import annotations

import unittest

from colemak_hangul_linux import VARIANTS, resolve_variant
from colemak_hangul_linux.spec import PRINTABLE_ASCII, load_spec
from colemak_hangul_linux.xkb import CHAR_TO_KEYSYM, W3C_TO_XKB


class SpecTests(unittest.TestCase):
    def setUp(self) -> None:
        self.spec = load_spec()

    def test_spec_metadata_and_altgr_omitted(self) -> None:
        self.assertEqual(self.spec.name, "colemakp")
        self.assertEqual(self.spec.version, "1.0.0")
        self.assertEqual(self.spec.geometry, "ANSI-104")
        self.assertEqual(self.spec.layers, ("base", "shift"))
        self.assertIsNone(self.spec.altgr)
        self.assertEqual(len(self.spec.keys), 47)

    def test_ascii_94_bijection_for_all_profiles(self) -> None:
        for profile in ("qwerty", "colemak", "colemakp"):
            chars = set()
            for key in self.spec.keys:
                pair = key.pair_for(profile)
                chars.add(pair.base)
                chars.add(pair.shift)
            self.assertEqual(chars, PRINTABLE_ASCII, profile)

    def test_origins_and_13_swaps(self) -> None:
        swaps = [k.code for k in self.spec.keys if k.origin == "colemakp_swap"]
        colemak_only = [k.code for k in self.spec.keys if k.origin == "colemak"]
        unchanged = [k.code for k in self.spec.keys if k.origin == "unchanged"]
        self.assertEqual(len(swaps), 13)
        self.assertEqual(len(colemak_only), 17)
        self.assertEqual(len(unchanged), 17)
        self.assertEqual(
            swaps,
            [
                "Backquote",
                "Digit1",
                "Digit2",
                "Digit3",
                "Digit4",
                "Digit5",
                "Digit6",
                "Digit7",
                "Digit8",
                "Digit9",
                "Digit0",
                "BracketLeft",
                "BracketRight",
            ],
        )

    def test_w3c_to_xkb_covers_all_47_keys_and_unique_keycodes(self) -> None:
        spec_codes = [k.code for k in self.spec.keys]
        self.assertEqual(set(W3C_TO_XKB.keys()), set(spec_codes))
        xkb_names = [v[0] for v in W3C_TO_XKB.values()]
        keycodes = [v[1] for v in W3C_TO_XKB.values()]
        self.assertEqual(len(set(xkb_names)), 47)
        self.assertEqual(len(set(keycodes)), 47)
        self.assertEqual(set(CHAR_TO_KEYSYM.keys()), PRINTABLE_ASCII)

    def test_variant_aliases(self) -> None:
        for variant in VARIANTS:
            self.assertEqual(resolve_variant(variant), variant)
        self.assertEqual(resolve_variant("colemakp-capslock-unmapped"), "colemakp")
        self.assertEqual(resolve_variant("colemak-capslock-unmapped"), "colemak")
        self.assertEqual(resolve_variant("colemakp-capslock-to-backspace"), "colemakp_caps_bksp")
        self.assertEqual(resolve_variant("colemak-capslock-to-backspace"), "colemak_caps_bksp")
        with self.assertRaises(ValueError):
            resolve_variant("nonexistent")


if __name__ == "__main__":
    unittest.main()
