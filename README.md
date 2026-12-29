<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/hero-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/hero-light.svg">
    <img src="./assets/readme/hero-light.svg" width="100%" alt="Colemak KRL — Linux XKB layouts and fcitx5/kime configs for Colemak and Colemakp with Korean Dubeolsik">
  </picture>
</p>

<p align="center"><strong>English</strong> · <a href="./README.ko.md">한국어</a></p>

Colemak KRL generates user-level Linux XKB layouts and Korean IME configurations (`fcitx5` and `kime`) directly from the [vimkim/colemakp](https://github.com/vimkim/colemakp) `spec/colemakp.json` v1.0.0 specification. It pairs Colemak or Colemakp with KS X 5002 Dubeolsik and maps `Right Alt` to `Hangul` without an `AltGr` layer.

## How it works

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/how-it-works-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/how-it-works-light.svg">
    <img src="./assets/readme/how-it-works-light.svg" width="100%" alt="Dataflow from spec/colemakp.json through XKB/IME generators, libxkbcommon/xkbcomp verification, and XDG manifest installation">
  </picture>
</p>

[`spec.py`](./colemak_krl/spec.py) validates the vendored 47-key [`spec/colemakp.json`](./spec/colemakp.json) bijection, then [`xkb.py`](./colemak_krl/xkb.py) emits all four XKB variants from `us(basic)` (omitting `us(colemak)` and `AltGr` so `<RALT>` and `<HNGL>` emit `Hangul` with zero modifier bits). [`fcitx5.py`](./colemak_krl/fcitx5.py) and [`kime.py`](./colemak_krl/kime.py) generate matching IME configs, [`verify.py`](./colemak_krl/verify.py) compiles every variant headlessly with `libxkbcommon` and `xkbcomp`, and [`installer.py`](./colemak_krl/installer.py) writes XDG files with rollback backups in `manifest.json`.

For deeper details on the input pipeline, a side-by-side comparison with alternatives (`keyd`/`kanata`, QMK, `xmodmap`, etc.), and known limitations, see [Design rationale, alternatives, and limitations (docs/architecture.md)](./docs/architecture.md).

## Quickstart

Browse tasks interactively with `just --choose`, or verify and install with `uv`:

```sh
just --choose
just check
just install
just uninstall
```

You can also invoke the CLI directly with `uv run colemak-krl` or `./bin/colemak-krl`.

## Proof

Verified headlessly on Linux (`uv`, `Python 3.14`, `libxkbcommon`, `xkbcomp`) via `just check`:

```text
Ran 15 tests in 1.297s

OK
OK colemakp            ctrl_preserve=False keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK colemak             ctrl_preserve=False keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK colemakp_caps_bksp  ctrl_preserve=False keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK colemak_caps_bksp   ctrl_preserve=False keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK colemakp            ctrl_preserve=True  keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK colemak             ctrl_preserve=True  keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK colemakp_caps_bksp  ctrl_preserve=True  keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK colemak_caps_bksp   ctrl_preserve=True  keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
```

## Usage and configuration

Install a single primary layout or switch between the four generated variants:

| Variant | Alias (`colemak-krw`) | XKB description | English layout | `CapsLock` |
| --- | --- | --- | --- | --- |
| `colemakp` (default) | `colemakp-capslock-unmapped` | `English (Colemakp KRL)` | `colemakp` | Untouched (`Caps_Lock`) |
| `colemak` | `colemak-capslock-unmapped` | `English (Colemak KRL)` | `colemak` | Untouched (`Caps_Lock`) |
| `colemakp_caps_bksp` | `colemakp-capslock-to-backspace` | `English (Colemakp KRL, Caps->Bksp)` | `colemakp` | `BackSpace` (`Shift+CapsLock` toggles Caps) |
| `colemak_caps_bksp` | `colemak-capslock-to-backspace` | `English (Colemak KRL, Caps->Bksp)` | `colemak` | `BackSpace` (`Shift+CapsLock` toggles Caps) |

### Shortcuts and Hangul composition

- Pressing `Ctrl+T` or `Alt+T` (physical `KeyF`, Colemak `t`) emits `Ctrl+t` or `Alt+t` in both English and Hangul modes. `fcitx5` keeps the display server on `colemak_krl-*` and sets `Layout=us` only on the `hangul` entry, while `kime` sets `preferred_direct: true` and reads hardware keycodes for Dubeolsik. Older `fcitx5` releases (`< 5.1.12`) had an `Alt` forwarding bug under `customXkbState` (`fcitx5-hangul#19`), which `uv run colemak-krl doctor` flags automatically.
- Standard XKB (`TWO_LEVEL`) is the default so `~/.config/xkb/types/complete` stays untouched. `Ctrl+Digit1` produces `Ctrl+!` and `Ctrl+BracketLeft` produces `Ctrl+{`. Pass `--ctrl-preserve` (or run `just install-ctrl-preserve`) to enable `COLEMAKP_SWAP` if you want Windows-style `Ctrl+1` and `Ctrl+[`.
- Generated `fcitx5` config clears `[Hotkey/AltTriggerKeys]` (no bare `Shift` trigger) and sets `WordCommit=False` in `conf/hangul.conf` so typing shifted twin consonants during active composition does not split syllables such as `살았다` into `살아ㅆ다`.

### Desktop setup

1. **KDE Plasma (Wayland or X11)** (primary): Run `just install` (or `just install-kime` for `kime`), then select Fcitx 5 (or `kime`) under System Settings, Keyboard, Virtual Keyboard. Pass `--enable-wayland-ime` for Chromium or Electron apps when needed.
2. **GNOME (Wayland)**: Use `fcitx5` (`just install`) and pick `colemak_krl` in Settings or `fcitx5`. Do not use `kime-wayland` on GNOME because Mutter does not implement `zwp_input_method_v2`.
3. **Hyprland (Wayland)**: Add the block below to `~/.config/hypr/hyprland.conf` (or swap `fcitx5 -d` for `kime`).
4. **X11**: Load directly with `setxkbmap -I"$HOME/.config/xkb" colemak_krl -variant colemakp` or let `fcitx5` manage the group layout.

```ini
input {
    kb_layout = colemak_krl
    kb_variant = colemakp
}
exec-once = fcitx5 -d
```

### Safe dry-run and non-destructive testing

Generate artifacts without touching `$HOME`, or test installation against temporary XDG directories:

```sh
uv run colemak-krl generate --out ./generated --variant colemakp --ime both
uv run colemak-krl install --ime both --config-home /tmp/test-cfg --state-home /tmp/test-state --dry-run
uv run colemak-krl doctor
```

If `fcitx5` is already running when you install, stop it cleanly first with `fcitx5-remote -e` or pass `--stop-fcitx5` so `fcitx5` does not overwrite `~/.config/fcitx5/profile` on exit.

### Real-app smoke checklist

- Confirm `Right Alt` toggles English and Hangul without opening window menu bars.
- Confirm `살았다`, `좋아졌다`, `깎았다`, and `닭이` commit cleanly without `살아ㅆ다` splits.
- Confirm `Ctrl+T` (physical `KeyF`) and `Alt+T` work in both English and Hangul modes.
- Confirm `Digit1` types `!`, `Shift+Digit1` types `1`, `BracketLeft` types `{`, `Shift+BracketLeft` types `[`, and `Ctrl+Digit1` triggers `Ctrl+!`.

## Development and license

```text
spec/colemakp.json              # Vendored SSOT v1.0.0 (47 keys)
colemak_krl/
  spec.py                       # SSOT loader and 94-ASCII bijection validator
  xkb.py                        # 4-variant XKB symbols, evdev.xml, opt-in types
  fcitx5.py                     # fcitx5 profile, config, and hangul.conf generator
  kime.py                       # kime config.yaml generator
  installer.py                  # XDG installer with backup manifest and rollback
  verify.py                     # Headless libxkbcommon + xkbcomp verifier
  doctor.py                     # DE, IME version, env, and anti-split auditor
  cli.py                        # CLI entrypoint (uv run colemak-krl / bin/colemak-krl)
scripts/render-readme-diagrams.sh
tests/                          # 15 unittest and CLI integration tests
```

Run the test suite, XKB verification, and diagram export locally:

```sh
just check
just readme-diagrams
```

- Layout specification SSOT: [vimkim/colemakp](https://github.com/vimkim/colemakp)
- Windows sibling implementation: [vimkim/colemak-krw](https://github.com/vimkim/colemak-krw)
