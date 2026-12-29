<p align="center"><strong>English</strong> · <a href="./README.ko.md">한국어</a></p>

# Colemak KRL

`colemak-krl` is the Linux XKB + Korean IME (`fcitx5` / `kime`) implementation of [vimkim/colemakp](https://github.com/vimkim/colemakp) (`spec/colemakp.json` v1.0.0). It generates user-level XKB layouts for all four `colemak` / `colemakp` variants with `Right Alt` mapped cleanly to `Hangul` (no `AltGr`), alongside ready-to-use `fcitx5` (`fcitx5-hangul`) and `kime` configurations, a `libxkbcommon` + `xkbcomp` verifier, and a reversible XDG installer.

## How it works

1. **Standard XKB base (`~/.config/xkb/symbols/colemak_krl`)**: Generated directly from the vendored [`spec/colemakp.json`](./spec/colemakp.json) SSOT, inheriting `us(basic)` (never `us(colemak)` or `level3(ralt_switch)`). `<RALT>` and `<HNGL>` emit `Hangul` (`ONE_LEVEL`, zero modifier bits) so `Right Alt` toggles Korean/English without triggering `AltGr` or opening app menu bars, while `<LALT>` remains `Alt_L`.
2. **Primary IME — `fcitx5` + `fcitx5-hangul`**: Keeps the display server layout on `colemak_krl-*` and sets `Layout=us` only inside `fcitx5` for the `hangul` input method. That gives two-state switching (`English <-> Hangul`) while keeping `Ctrl+T` and `Alt+T` on Colemak positions in both modes.
3. **Secondary IME — `kime`**: Sets `latin.preferred_direct: true` (passing English and all `Ctrl`/`Alt`/`Super` chords through to XKB `colemak_krl`) and `hangul.layout: dubeolsik` (reading hardware keycodes directly) with `AltR`/`Hangul` toggle.

## Variants

| Variant | Alias (`colemak-krw`) | XKB description | English layout | `CapsLock` |
| --- | --- | --- | --- | --- |
| `colemakp` *(default)* | `colemakp-capslock-unmapped` | `English (Colemakp KRL)` | `colemakp` | Untouched (`Caps_Lock`) |
| `colemak` | `colemak-capslock-unmapped` | `English (Colemak KRL)` | `colemak` | Untouched (`Caps_Lock`) |
| `colemakp_caps_bksp` | `colemakp-capslock-to-backspace` | `English (Colemakp KRL, Caps->Bksp)` | `colemakp` | `BackSpace` (`Shift+CapsLock` toggles Caps) |
| `colemak_caps_bksp` | `colemak-capslock-to-backspace` | `English (Colemak KRL, Caps->Bksp)` | `colemak` | `BackSpace` (`Shift+CapsLock` toggles Caps) |

## Shortcut and Hangul composition design

- **`Ctrl+T` / `Alt+T` follow Colemak in both English and Hangul modes**: Pressing physical `KeyF` (`t` in Colemak) with `Ctrl` or `Alt` emits `Ctrl+t` / `Alt+t` in both modes (`fcitx5` virtual `Layout=us` + `kime` hardware keycode reading). Note: older `fcitx5` releases (`< 5.1.12`) had an `Alt` forwarding bug under `customXkbState` (`fcitx5-hangul#19`); `colemak-krl doctor` checks your installed version.
- **Simple standard XKB for `colemakp` symbols by default**: Pressing `Ctrl+Digit1` produces `Ctrl+!` and `Ctrl+BracketLeft` produces `Ctrl+{`, matching the base symbols without installing custom `~/.config/xkb/types/complete` overrides. If you specifically want Windows-style `Ctrl+1` / `Ctrl+[` (`COLEMAKP_SWAP`), opt in with `--ctrl-preserve` (`just install-ctrl-preserve`).
- **Anti-`살아ㅆ` safeguards**: Generated `fcitx5` config clears `[Hotkey/AltTriggerKeys]` (no bare `Shift` hotkey) and sets `WordCommit=False` in `conf/hangul.conf` so typing shifted twin consonants (`ㅆ`, `ㄲ`, `ㅃ`, `ㄸ`, `ㅉ`) during active composition does not split syllables prematurely.

## Desktop setup

1. **KDE Plasma (Wayland / X11)** *(recommended)*:
   - Run `just install` (or `just install-kime` if using `kime`).
   - Open **System Settings -> Keyboard -> Virtual Keyboard** and select **Fcitx 5** (or `kime`).
   - For XWayland/Electron apps on Plasma Wayland, pass `--enable-wayland-ime` (Chromium/Electron/VS Code) or set `XMODIFIERS=@im=fcitx` only where needed.
2. **GNOME (Wayland)**:
   - Use **`fcitx5`** (`just install`). Do **not** use `kime-wayland` on GNOME Wayland because Mutter does not implement `zwp_input_method_v2`.
   - Select the `colemak_krl` layout in GNOME Settings or manage input via `fcitx5`.
3. **Hyprland (Wayland)**:
   - Add to `~/.config/hypr/hyprland.conf`:
     ```ini
     input {
         kb_layout = colemak_krl
         kb_variant = colemakp
     }
     exec-once = fcitx5 -d
     ```
   - (`kime` also works on Hyprland via `exec-once = kime`.)
4. **X11**:
   - Load directly with `setxkbmap -I"$HOME/.config/xkb" colemak_krl -variant colemakp` (or let `fcitx5` manage the group layout).

## Quickstart

Browse tasks interactively with `just --choose`, or run commands directly with `uv` (or `./bin/colemak-krl`):

```sh
just --choose
just check
just doctor
just install          # standard XKB + fcitx5 (colemakp)
just install-kime     # standard XKB + kime (KDE Plasma / Hyprland)
just uninstall        # remove managed files and restore backups
```

To test generation or installation without modifying `$HOME`:

```sh
uv run colemak-krl generate --out ./generated --variant colemakp --ime both
uv run colemak-krl verify
uv run colemak-krl install --ime both --config-home /tmp/test-cfg --state-home /tmp/test-state --dry-run
```

If `fcitx5` is running when installing, stop it cleanly first (`fcitx5-remote -e`) or pass `--stop-fcitx5` so `fcitx5` does not overwrite `~/.config/fcitx5/profile` on exit.

## Real-app smoke checklist

After logging in with the installed config, verify in terminal, editor, and browser:

- [ ] `Right Alt` toggles `English (colemakp) <-> Hangul` without opening the window menu bar.
- [ ] Typing `살았다`, `좋아졌다`, `깎았다`, `닭이` commits cleanly without `살아ㅆ다` splits.
- [ ] `Ctrl+T` (physical `KeyF`) and `Alt+T` work in both English and Hangul modes.
- [ ] `Digit1` -> `!`, `Shift+Digit1` -> `1`, `BracketLeft` -> `{`, `Shift+BracketLeft` -> `[`, and `Ctrl+Digit1` -> `Ctrl+!`.

## Proof

Verified headlessly on Linux with `uv` (`Python 3.14`), `libxkbcommon`, and `xkbcomp`:

```text
Ran 15 tests in 1.357s — OK
OK colemakp            ctrl_preserve=False keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK colemak             ctrl_preserve=False keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK colemakp_caps_bksp  ctrl_preserve=False keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK colemak_caps_bksp   ctrl_preserve=False keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
```
