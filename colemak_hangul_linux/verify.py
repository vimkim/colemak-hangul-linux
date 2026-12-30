"""Headless libxkbcommon + xkbcomp verifier for all four colemak-hangul-linux variants."""

from __future__ import annotations

import ctypes
import ctypes.util
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from . import HANGUL_XKB_METADATA, HANGUL_XKB_VARIANTS, VARIANT_METADATA, VARIANTS
from .spec import ColemakSpec, load_spec
from .xkb import (
    SPECIAL_KEYCODES,
    W3C_TO_XKB,
    keysym_for_char,
    render_full_keymap,
    write_xkb_tree,
)

XKB_CONTEXT_NO_DEFAULT_INCLUDES = 1
XKB_KEYMAP_FORMAT_TEXT_V1 = 1
XKB_KEY_UP = 0
XKB_KEY_DOWN = 1
XKB_STATE_MODS_DEPRESSED = 1 << 0
XKB_STATE_MODS_LATCHED = 1 << 1
XKB_STATE_MODS_LOCKED = 1 << 2
XKB_STATE_MODS_EFFECTIVE = XKB_STATE_MODS_DEPRESSED | XKB_STATE_MODS_LATCHED | XKB_STATE_MODS_LOCKED
XKB_CONSUMED_MODE_XKB = 0

FALLBACK_LIBXKBCOMMON_PATHS = (
    "/usr/lib64/libxkbcommon.so.0",
    "/usr/lib/x86_64-linux-gnu/libxkbcommon.so.0",
    "/usr/lib/aarch64-linux-gnu/libxkbcommon.so.0",
    "/usr/lib/libxkbcommon.so.0",
)


class _RuleNames(ctypes.Structure):
    _fields_ = [
        ("rules", ctypes.c_char_p),
        ("model", ctypes.c_char_p),
        ("layout", ctypes.c_char_p),
        ("variant", ctypes.c_char_p),
        ("options", ctypes.c_char_p),
    ]


@dataclass(frozen=True)
class VariantCheckResult:
    """Verification summary for one XKB variant."""

    variant: str
    ctrl_preserve: bool
    keys_checked: int
    colemak_shortcuts_checked: int
    swap_shortcuts_checked: int
    xkbcomp_checked: bool


def load_libxkbcommon() -> ctypes.CDLL:
    """Load libxkbcommon.so.0 via find_library or distro fallback paths."""
    candidates: list[str] = []
    found = ctypes.util.find_library("xkbcommon")
    if found:
        candidates.append(found)
    candidates.extend(FALLBACK_LIBXKBCOMMON_PATHS)

    last_err: OSError | None = None
    for candidate in candidates:
        try:
            lib = ctypes.CDLL(candidate)
            _configure_bindings(lib)
            return lib
        except OSError as exc:
            last_err = exc
    raise RuntimeError(f"Could not load libxkbcommon.so.0 (tried {candidates}): {last_err}")


def _configure_bindings(lib: ctypes.CDLL) -> None:
    c_vp = ctypes.c_void_p
    c_u32 = ctypes.c_uint32
    c_i32 = ctypes.c_int

    lib.xkb_context_new.argtypes = [c_i32]
    lib.xkb_context_new.restype = c_vp
    lib.xkb_context_unref.argtypes = [c_vp]
    lib.xkb_context_unref.restype = None
    lib.xkb_context_include_path_append.argtypes = [c_vp, ctypes.c_char_p]
    lib.xkb_context_include_path_append.restype = c_i32
    lib.xkb_context_include_path_append_default.argtypes = [c_vp]
    lib.xkb_context_include_path_append_default.restype = c_i32
    lib.xkb_keymap_new_from_names.argtypes = [c_vp, ctypes.POINTER(_RuleNames), c_i32]
    lib.xkb_keymap_new_from_names.restype = c_vp
    lib.xkb_keymap_unref.argtypes = [c_vp]
    lib.xkb_keymap_unref.restype = None
    lib.xkb_keymap_mod_get_index.argtypes = [c_vp, ctypes.c_char_p]
    lib.xkb_keymap_mod_get_index.restype = c_u32
    lib.xkb_state_new.argtypes = [c_vp]
    lib.xkb_state_new.restype = c_vp
    lib.xkb_state_unref.argtypes = [c_vp]
    lib.xkb_state_unref.restype = None
    lib.xkb_state_update_mask.argtypes = [c_vp, c_u32, c_u32, c_u32, c_u32, c_u32, c_u32]
    lib.xkb_state_update_mask.restype = c_i32
    lib.xkb_state_update_key.argtypes = [c_vp, c_u32, c_i32]
    lib.xkb_state_update_key.restype = c_i32
    lib.xkb_state_serialize_mods.argtypes = [c_vp, c_i32]
    lib.xkb_state_serialize_mods.restype = c_u32
    lib.xkb_state_key_get_one_sym.argtypes = [c_vp, c_u32]
    lib.xkb_state_key_get_one_sym.restype = c_u32
    lib.xkb_state_key_get_consumed_mods2.argtypes = [c_vp, c_u32, c_i32]
    lib.xkb_state_key_get_consumed_mods2.restype = c_u32
    lib.xkb_keysym_get_name.argtypes = [c_u32, ctypes.c_char_p, ctypes.c_size_t]
    lib.xkb_keysym_get_name.restype = c_i32


def _keysym_name(lib: ctypes.CDLL, sym: int) -> str:
    buf = ctypes.create_string_buffer(64)
    lib.xkb_keysym_get_name(sym, buf, 64)
    return buf.value.decode("ascii")


def _query_key(
    lib: ctypes.CDLL,
    state: int,
    keycode: int,
    depressed: int = 0,
    locked: int = 0,
) -> tuple[str, int]:
    lib.xkb_state_update_mask(state, depressed, 0, locked, 0, 0, 0)
    sym = lib.xkb_state_key_get_one_sym(state, keycode)
    consumed = lib.xkb_state_key_get_consumed_mods2(state, keycode, XKB_CONSUMED_MODE_XKB)
    return _keysym_name(lib, sym), consumed


def _verify_xkbcomp(xkb_dir: Path, variant: str, ctrl_preserve: bool) -> bool:
    xkbcomp = shutil.which("xkbcomp")
    if not xkbcomp:
        return False
    keymap_src = render_full_keymap(variant=variant, ctrl_preserve=ctrl_preserve)
    with tempfile.TemporaryDirectory(prefix="colemak-hangul-linux-xkbcomp-") as tmp:
        out_xkm = Path(tmp) / f"{variant}.xkm"
        proc = subprocess.run(
            [xkbcomp, f"-I{xkb_dir}", "-w", "0", "-", str(out_xkm)],
            input=keymap_src,
            text=True,
            capture_output=True,
        )
        if proc.returncode != 0 or not out_xkm.exists() or out_xkm.stat().st_size == 0:
            raise AssertionError(
                f"xkbcomp failed for variant={variant} (ctrl_preserve={ctrl_preserve}): {proc.stderr}"
            )
    return True


def _verify_variant(
    lib: ctypes.CDLL,
    ctx: int,
    xkb_dir: Path,
    spec: ColemakSpec,
    variant: str,
    ctrl_preserve: bool,
) -> VariantCheckResult:
    names = _RuleNames(
        rules=b"evdev",
        model=b"pc104",
        layout=b"colemak_hangul",
        variant=variant.encode("ascii"),
        options=b"",
    )
    keymap = lib.xkb_keymap_new_from_names(ctx, ctypes.byref(names), 0)
    if not keymap:
        raise AssertionError(f"Failed to compile XKB keymap for variant={variant!r} in {xkb_dir}")

    try:
        is_hangul_base = variant in HANGUL_XKB_VARIANTS
        meta = HANGUL_XKB_METADATA[variant] if is_hangul_base else VARIANT_METADATA[variant]
        profile = str(meta["profile"])
        caps_bksp = bool(meta["capslock_as_backspace"])

        shift_bit = 1 << lib.xkb_keymap_mod_get_index(keymap, b"Shift")
        lock_bit = 1 << lib.xkb_keymap_mod_get_index(keymap, b"Lock")
        ctrl_bit = 1 << lib.xkb_keymap_mod_get_index(keymap, b"Control")
        mod1_bit = 1 << lib.xkb_keymap_mod_get_index(keymap, b"Mod1")

        state = lib.xkb_state_new(keymap)
        assert state
        try:
            # 1 & 2: 47 ANSI-104 keys (base, shift, CapsLock)
            for key in spec.keys:
                _, kc = W3C_TO_XKB[key.code]
                if is_hangul_base:
                    pair = (
                        key.pair_for("colemakp")
                        if key.origin == "colemakp_swap"
                        else key.pair_for("qwerty")
                    )
                else:
                    pair = key.pair_for(profile)
                expected_base = keysym_for_char(pair.base)
                expected_shift = keysym_for_char(pair.shift)

                got_base, _ = _query_key(lib, state, kc)
                assert got_base == expected_base, (
                    f"{variant} {key.code} base: expected {expected_base}, got {got_base}"
                )
                got_shift, _ = _query_key(lib, state, kc, depressed=shift_bit)
                assert got_shift == expected_shift, (
                    f"{variant} {key.code} shift: expected {expected_shift}, got {got_shift}"
                )

                is_alpha = pair.base.isalpha() and pair.shift.isalpha()
                expected_caps = expected_shift if is_alpha else expected_base
                got_caps, _ = _query_key(lib, state, kc, locked=lock_bit)
                assert got_caps == expected_caps, (
                    f"{variant} {key.code} caps: expected {expected_caps}, got {got_caps}"
                )

            # 3: 17 Colemak remapped shortcut keys (Ctrl+<key> and Alt+<key>)
            colemak_shortcuts = 0
            for key in spec.keys:
                if key.origin != "colemak":
                    continue
                colemak_shortcuts += 1
                if is_hangul_base:
                    continue
                _, kc = W3C_TO_XKB[key.code]
                expected_sym = keysym_for_char(key.colemak.base)
                for mod_name, mod_bit in (("Ctrl", ctrl_bit), ("Alt", mod1_bit)):
                    sym, consumed = _query_key(lib, state, kc, depressed=mod_bit)
                    assert sym == expected_sym, (
                        f"{variant} {mod_name}+{key.code}: expected {expected_sym}, got {sym}"
                    )
                    assert (consumed & mod_bit) == 0, (
                        f"{variant} {mod_name}+{key.code}: modifier was consumed ({consumed:#x})"
                    )

            # 4: 13 colemakp_swap keys under Ctrl / Alt / Ctrl+Shift
            swap_shortcuts = 0
            for key in spec.keys:
                if key.origin != "colemakp_swap":
                    continue
                swap_shortcuts += 1
                _, kc = W3C_TO_XKB[key.code]
                pair = key.pair_for(profile)
                if profile == "colemakp" and ctrl_preserve:
                    exp_mod = keysym_for_char(pair.shift)
                    exp_mod_shift = keysym_for_char(pair.base)
                else:
                    exp_mod = keysym_for_char(pair.base)
                    exp_mod_shift = keysym_for_char(pair.shift)

                for mod_name, mod_bit in (("Ctrl", ctrl_bit), ("Alt", mod1_bit)):
                    sym, consumed = _query_key(lib, state, kc, depressed=mod_bit)
                    assert sym == exp_mod, (
                        f"{variant} {mod_name}+{key.code}: expected {exp_mod}, got {sym}"
                    )
                    assert (consumed & mod_bit) == 0, (
                        f"{variant} {mod_name}+{key.code}: modifier consumed"
                    )

                sym_cs, consumed_cs = _query_key(lib, state, kc, depressed=ctrl_bit | shift_bit)
                assert sym_cs == exp_mod_shift, (
                    f"{variant} Ctrl+Shift+{key.code}: expected {exp_mod_shift}, got {sym_cs}"
                )
                assert (consumed_cs & ctrl_bit) == 0, (
                    f"{variant} Ctrl+Shift+{key.code}: Control consumed"
                )
                if profile == "colemakp" and ctrl_preserve:
                    assert (consumed_cs & shift_bit) == 0, (
                        f"{variant} Ctrl+Shift+{key.code}: Shift consumed"
                    )

            # 5: Right Alt -> Hangul with zero modifiers, Left Alt -> Alt_L with Mod1, Hangul -> Hangul
            ralt_sym, _ = _query_key(lib, state, SPECIAL_KEYCODES["AltRight"])
            assert ralt_sym == "Hangul", f"{variant} RALT: expected Hangul, got {ralt_sym}"
            hngl_sym, _ = _query_key(lib, state, SPECIAL_KEYCODES["Hangul"])
            assert hngl_sym == "Hangul", f"{variant} HNGL: expected Hangul, got {hngl_sym}"
            lalt_sym, _ = _query_key(lib, state, SPECIAL_KEYCODES["AltLeft"])
            assert lalt_sym == "Alt_L", f"{variant} LALT: expected Alt_L, got {lalt_sym}"
        finally:
            lib.xkb_state_unref(state)

        # Stateful key press checks for RALT, LALT, and CAPS
        st_ralt = lib.xkb_state_new(keymap)
        try:
            lib.xkb_state_update_key(st_ralt, SPECIAL_KEYCODES["AltRight"], XKB_KEY_DOWN)
            eff = lib.xkb_state_serialize_mods(st_ralt, XKB_STATE_MODS_EFFECTIVE)
            assert eff == 0, f"{variant} RALT set modifier bits {eff:#x} (AltGr leak)"
        finally:
            lib.xkb_state_unref(st_ralt)

        st_lalt = lib.xkb_state_new(keymap)
        try:
            lib.xkb_state_update_key(st_lalt, SPECIAL_KEYCODES["AltLeft"], XKB_KEY_DOWN)
            eff = lib.xkb_state_serialize_mods(st_lalt, XKB_STATE_MODS_EFFECTIVE)
            assert (eff & mod1_bit) == mod1_bit, f"{variant} LALT missing Mod1 ({eff:#x})"
        finally:
            lib.xkb_state_unref(st_lalt)

        st_caps = lib.xkb_state_new(keymap)
        try:
            caps_kc = SPECIAL_KEYCODES["CapsLock"]
            lshift_kc = SPECIAL_KEYCODES["ShiftLeft"]
            bare_sym = _keysym_name(lib, lib.xkb_state_key_get_one_sym(st_caps, caps_kc))
            lib.xkb_state_update_key(st_caps, caps_kc, XKB_KEY_DOWN)
            lib.xkb_state_update_key(st_caps, caps_kc, XKB_KEY_UP)
            locked_after_bare = lib.xkb_state_serialize_mods(st_caps, XKB_STATE_MODS_LOCKED)
            if caps_bksp:
                assert bare_sym == "BackSpace", f"{variant} CAPS bare: {bare_sym}"
                assert (locked_after_bare & lock_bit) == 0, (
                    f"{variant} bare CAPS must not lock Lock"
                )
                lib.xkb_state_update_key(st_caps, lshift_kc, XKB_KEY_DOWN)
                shift_sym = _keysym_name(lib, lib.xkb_state_key_get_one_sym(st_caps, caps_kc))
                assert shift_sym == "Caps_Lock", f"{variant} Shift+CAPS: {shift_sym}"
                lib.xkb_state_update_key(st_caps, caps_kc, XKB_KEY_DOWN)
                lib.xkb_state_update_key(st_caps, caps_kc, XKB_KEY_UP)
                lib.xkb_state_update_key(st_caps, lshift_kc, XKB_KEY_UP)
                locked_after_shift = lib.xkb_state_serialize_mods(st_caps, XKB_STATE_MODS_LOCKED)
                assert (locked_after_shift & lock_bit) == lock_bit, (
                    f"{variant} Shift+CAPS failed to toggle Lock on"
                )
                # Toggle back off
                lib.xkb_state_update_key(st_caps, lshift_kc, XKB_KEY_DOWN)
                lib.xkb_state_update_key(st_caps, caps_kc, XKB_KEY_DOWN)
                lib.xkb_state_update_key(st_caps, caps_kc, XKB_KEY_UP)
                lib.xkb_state_update_key(st_caps, lshift_kc, XKB_KEY_UP)
                locked_off = lib.xkb_state_serialize_mods(st_caps, XKB_STATE_MODS_LOCKED)
                assert (locked_off & lock_bit) == 0, (
                    f"{variant} second Shift+CAPS failed to toggle Lock off"
                )
            else:
                assert bare_sym == "Caps_Lock", f"{variant} CAPS bare: {bare_sym}"
                assert (locked_after_bare & lock_bit) == lock_bit, (
                    f"{variant} bare CAPS failed to lock Lock"
                )
        finally:
            lib.xkb_state_unref(st_caps)

        xkbcomp_ok = _verify_xkbcomp(xkb_dir, variant, ctrl_preserve)
        return VariantCheckResult(
            variant=variant,
            ctrl_preserve=ctrl_preserve,
            keys_checked=len(spec.keys),
            colemak_shortcuts_checked=colemak_shortcuts,
            swap_shortcuts_checked=swap_shortcuts,
            xkbcomp_checked=xkbcomp_ok,
        )
    finally:
        lib.xkb_keymap_unref(keymap)


def verify_xkb_dir(
    xkb_dir: Path | None = None,
    *,
    ctrl_preserve: bool = False,
    spec: ColemakSpec | None = None,
) -> list[VariantCheckResult]:
    """Verify generated or existing XKB tree against spec/colemakp.json."""
    loaded_spec = spec or load_spec()
    lib = load_libxkbcommon()

    if xkb_dir is None:
        with tempfile.TemporaryDirectory(prefix="colemak-hangul-linux-verify-") as tmp:
            tmp_xkb = Path(tmp) / "xkb"
            write_xkb_tree(tmp_xkb, loaded_spec, ctrl_preserve=ctrl_preserve)
            return _verify_dir_inner(lib, tmp_xkb, loaded_spec, ctrl_preserve=ctrl_preserve)
    return _verify_dir_inner(lib, xkb_dir, loaded_spec, ctrl_preserve=ctrl_preserve)


def _verify_dir_inner(
    lib: ctypes.CDLL,
    xkb_dir: Path,
    spec: ColemakSpec,
    *,
    ctrl_preserve: bool,
) -> list[VariantCheckResult]:
    ctx = lib.xkb_context_new(XKB_CONTEXT_NO_DEFAULT_INCLUDES)
    if not ctx:
        raise RuntimeError("Failed to create xkb_context")
    try:
        if lib.xkb_context_include_path_append(ctx, str(xkb_dir).encode("utf-8")) != 1:
            raise RuntimeError(f"Failed to add XKB include path: {xkb_dir}")
        if lib.xkb_context_include_path_append_default(ctx) != 1:
            raise RuntimeError("Failed to append default XKB include paths")

        return [
            _verify_variant(lib, ctx, xkb_dir, spec, variant, ctrl_preserve)
            for variant in (*VARIANTS, *HANGUL_XKB_VARIANTS)
        ]
    finally:
        lib.xkb_context_unref(ctx)
