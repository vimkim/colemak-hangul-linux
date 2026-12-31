<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/hero-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/hero-light.svg">
    <img src="./assets/readme/hero-light.svg" width="100%" alt="colemak-hangul-linux: Linux XKB layouts and fcitx5/kime configs for Colemak and Colemakp with Korean Dubeolsik">
  </picture>
</p>

<p align="center"><a href="./README.md">한국어</a> · <strong>English</strong></p>

This tool sets up Colemak or Colemakp for English typing and Dubeolsik for Korean on Linux, using `Right Alt` to switch between them. It supports `fcitx5` and `kime`, installs safely inside `$HOME` without root access or touching system files, and backs up existing configs automatically so uninstall restores them.

## Why this exists

Pairing Colemak/Colemakp with Korean Dubeolsik on Linux often breaks on `Right Alt` and shortcuts because the stock `us(colemak)` layout turns `Right Alt` into `AltGr`. After using `colemakp` with MSKLC 1.4 and Nalgaeset on Windows since 2015 until a December 2026 Windows bug pushed me (`vimkim`) to write [vimkim/colemak-hangul-win](https://github.com/vimkim/colemak-hangul-win), I built this companion tool to keep the exact same keymap and `Right Alt` Hangul switching on Linux.

As a daily Linux user across Ubuntu, Rocky Linux, Fedora, Arch Linux, and multiple desktop environments, I spent years wrestling with IMEs such as `fcitx` and `kime`. At times I even edited `/usr/share/X11/xkb/symbols/us` directly with `sudo` just to make the layout work, until AI helped me find this clean, optimal setup that lives entirely in `$HOME` without touching system files.

Both projects are open source and maintained from daily Windows and Linux use; report bugs or suggest features in [GitHub Issues](https://github.com/vimkim/colemak-hangul-linux/issues).

## Choose your options

Pick four options before installing. If you are not sure, start with the default (`colemakp` + `fcitx5`).

1. **English layout**: `Colemak` or `Colemakp`. `Colemakp` swaps `Shift` on the 13 number-row and bracket keys (`` `1234567890 `` and `[ ]`), so pressing `1` types `!` and `Shift+1` types `1`. The same rule applies in Hangul mode.
2. **`CapsLock` key**: keep it untouched (default) or turn it into `BackSpace` (`_caps_bksp`). With `_caps_bksp`, `Shift+CapsLock` still toggles Caps Lock.
3. **Korean IME**:
   - `fcitx5` (recommended default): works broadly across Ubuntu, Arch, KDE Plasma, GNOME, and Hyprland.
   - `kime`: lightweight Rust IME. Do not use it on GNOME Wayland.
   - `both`: installs configs for both IMEs. (You can also pass `--ime xkb-only` to the CLI if you only want the keyboard layout.)
4. **`--ctrl-preserve` (optional)**:
   - Off (default): standard XKB behavior, so `Ctrl+1` sends `Ctrl+!` and `Ctrl+[` sends `Ctrl+{`.
   - On (`--ctrl-preserve`): enables the `COLEMAKP_SWAP` type so `Ctrl+1` and `Ctrl+[` stay as physical digits and brackets for browser tab switching or Vim ESC.

| Variant (`--variant`) | Alias (`colemak-hangul-win`) | XKB display name | English layout | `CapsLock` behavior | Who should pick it |
| --- | --- | --- | --- | --- | --- |
| `colemakp` (default) | `colemakp-capslock-unmapped` | `English (Colemakp Hangul)` | `Colemakp` | Untouched (`Caps_Lock`) | Want unshifted number-row symbols and normal `CapsLock` |
| `colemak` | `colemak-capslock-unmapped` | `English (Colemak Hangul)` | `Colemak` | Untouched (`Caps_Lock`) | Want plain Colemak paired with Dubeolsik |
| `colemakp_caps_bksp` | `colemakp-capslock-to-backspace` | `English (Colemakp Hangul, Caps->Bksp)` | `Colemakp` | `BackSpace` (`Shift+CapsLock` toggles Caps) | Want `Colemakp` plus `CapsLock -> BackSpace` |
| `colemak_caps_bksp` | `colemak-capslock-to-backspace` | `English (Colemak Hangul, Caps->Bksp)` | `Colemak` | `BackSpace` (`Shift+CapsLock` toggles Caps) | Want plain Colemak plus `CapsLock -> BackSpace` |

## Install

### Prerequisites

- `git`
- `uv` (Python runner and package manager)
- `fcitx5` and `fcitx5-hangul` (or `kime`)
- `just` (optional: you can run `uv run colemak-hangul-linux` directly instead)

### Steps

1. Clone the repository and enter the directory.

   ```sh
   git clone https://github.com/vimkim/colemak-hangul-linux.git
   cd colemak-hangul-linux
   ```

2. Run the default installer (`colemakp` + `fcitx5`).

   ```sh
   just install
   ```

   To pick another preset, run one of these `just` recipes instead:

   ```sh
   just install-colemak
   just install-kime
   just install-colemakp-caps-bksp
   just install-colemak-caps-bksp
   just install-both
   just install-ctrl-preserve
   ```

   Without `just`, or to combine flags such as `colemakp_caps_bksp` + `kime` or `--ctrl-preserve` + `--stop-fcitx5`, call the CLI directly:

   ```sh
   uv run colemak-hangul-linux install --variant colemakp --ime fcitx5
   uv run colemak-hangul-linux install --variant colemakp_caps_bksp --ime kime
   uv run colemak-hangul-linux install --variant colemakp --ime fcitx5 --ctrl-preserve --stop-fcitx5
   ```

**Warning:** If `fcitx5` is already running, it can overwrite `profile` on exit with its in-memory copy. Stop it first with `fcitx5-remote -e` or pass `--stop-fcitx5`. The installer replaces `fcitx5/profile`, `fcitx5/config`, `fcitx5/conf/hangul.conf`, and `kime/config.yaml` instead of merging them, and backs up any existing files first.

### Desktop activation

After installing, select the IME or layout once in your desktop environment:

- **KDE Plasma (Wayland / X11)**: Open System Settings, Keyboard, Virtual Keyboard and pick Fcitx 5 (or `kime`). Pass `--enable-wayland-ime` for Chromium or Electron apps if needed.
- **GNOME (Wayland)**: Use `fcitx5` (`just install`) and choose `colemak_hangul` in Settings or `fcitx5`. Do not use `kime-wayland` on GNOME because Mutter does not implement `zwp_input_method_v2`.
- **Hyprland (Wayland)**: Add the block below to `~/.config/hypr/hyprland.conf` (swap `fcitx5 -d` for `kime` if you use `kime`).
- **X11**: Apply directly with `setxkbmap -I"$HOME/.config/xkb" colemak_hangul -variant colemakp` or let `fcitx5` manage the group layout.

```ini
input {
    kb_layout = colemak_hangul
    kb_variant = colemakp
}
exec-once = fcitx5 -d
```

## Usage tips and uninstall

### Everyday usage and quick smoke test

Try these four checks in any text field after activation:

- Press `Right Alt` once and confirm English and Hangul toggle without opening window menu bars.
- Type `살았다`, `좋아졌다`, `깎았다`, and `닭이` and confirm they do not split into forms like `살아ㅆ다`. (Generated `fcitx5` config clears `[Hotkey/AltTriggerKeys]` to stop bare `Shift` triggers and sets `WordCommit=False` in `conf/hangul.conf`.)
- Confirm `Ctrl+T` (physical `KeyF`) and `Alt+T` work in both English and Hangul modes. (Older `fcitx5` versions below 5.1.12 have an `Alt` forwarding bug, `fcitx5-hangul#19`.)
- On `Colemakp`, confirm `Digit1` types `!`, `Shift+Digit1` types `1`, `BracketLeft` types `{`, and `Shift+BracketLeft` types `[` (`Ctrl+Digit1` sends `Ctrl+!` by default, or `Ctrl+1` with `--ctrl-preserve`).

If `Right Alt` Hangul toggling does not work, opens window menus, or KDE/IME changes do not take effect, see [`docs/troubleshooting-right-alt.md`](./docs/troubleshooting-right-alt.md) (in Korean).

### Preview and diagnostics

Generate files without touching `$HOME`, dry-run an install into temporary directories, or inspect your session and `fcitx5` version with `doctor`:

```sh
uv run colemak-hangul-linux generate --out ./generated --variant colemakp --ime both
uv run colemak-hangul-linux install --ime both --config-home /tmp/test-cfg --state-home /tmp/test-state --dry-run
uv run colemak-hangul-linux doctor
```

### Uninstall

Remove files installed by `colemak-hangul-linux` and restore any backed-up configs:

```sh
just uninstall
uv run colemak-hangul-linux uninstall --ime all
```

Backups and the install ledger live under `~/.local/state/colemak-hangul-linux/manifest.json` and `backups/`.

## How it works

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/how-it-works-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/how-it-works-light.svg">
    <img src="./assets/readme/how-it-works-light.svg" width="100%" alt="Dataflow from spec/colemakp.json through XKB/IME generators, libxkbcommon/xkbcomp verification, and XDG manifest installation">
  </picture>
</p>

[`spec.py`](./colemak_hangul_linux/spec.py) validates the vendored 47-key [`spec/colemakp.json`](./spec/colemakp.json) bijection, and [`xkb.py`](./colemak_hangul_linux/xkb.py) generates four Latin variants and two Hangul helper variants from `us(basic)`. It omits `us(colemak)` and `AltGr` so `<RALT>` and `<HNGL>` emit `Hangul` with zero modifier bits.

- **`fcitx5` ([`fcitx5.py`](./colemak_hangul_linux/fcitx5.py))**: Keeps the display server on `colemak_hangul-<variant>` so shortcuts follow Colemak positions, and assigns `hangul_colemakp` (or `hangul_colemakp_caps_bksp`) to the `hangul` entry on `colemakp` variants so the 13 swapped keys match English. Non-`p` `colemak` variants keep `Layout=us`.
- **`kime` ([`kime.py`](./colemak_hangul_linux/kime.py))**: Sets `preferred_direct: true` so Latin typing passes straight through XKB and reads hardware keycodes for Dubeolsik. On `colemakp` variants, it emits `layouts/dubeolsik_colemakp.yaml` to match the same 13-key swap.
- **Opt-in `--ctrl-preserve`**: Adds `COLEMAKP_SWAP` under `~/.config/xkb/types/colemak_hangul` and `types/complete` instead of default `TWO_LEVEL`, keeping `Ctrl+1` and `Ctrl+[` on physical digits and brackets.
- **Verification and install**: [`verify.py`](./colemak_hangul_linux/verify.py) checks every variant headlessly with `libxkbcommon` and `xkbcomp`, and [`installer.py`](./colemak_hangul_linux/installer.py) writes XDG files with rollback backups in `manifest.json`.

For pipeline details, a comparison with alternatives (`keyd`/`kanata`, QMK, `xmodmap`), and known limitations, see [Design rationale, alternatives, and limitations (docs/architecture.en.md)](./docs/architecture.en.md).

## Development and verification

Common development recipes:

```sh
just --choose
just check
just verify
just verify-ctrl-preserve
just keymap
just readme-diagrams
```

Verified output from `just check` on Linux (`uv`, `Python 3.14`, `libxkbcommon`, `xkbcomp`):

```text
Ran 15 tests in 2.383s

OK
OK colemakp            ctrl_preserve=False keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK colemak             ctrl_preserve=False keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK colemakp_caps_bksp  ctrl_preserve=False keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK colemak_caps_bksp   ctrl_preserve=False keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK hangul_colemakp     ctrl_preserve=False keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK hangul_colemakp_caps_bksp ctrl_preserve=False keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK colemakp            ctrl_preserve=True  keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK colemak             ctrl_preserve=True  keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK colemakp_caps_bksp  ctrl_preserve=True  keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK colemak_caps_bksp   ctrl_preserve=True  keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK hangul_colemakp     ctrl_preserve=True  keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK hangul_colemakp_caps_bksp ctrl_preserve=True  keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
```

### Repository layout

```text
LICENSE
spec/colemakp.json
colemak_hangul_linux/
  spec.py
  xkb.py
  fcitx5.py
  kime.py
  installer.py
  verify.py
  doctor.py
  cli.py
docs/
  architecture.md
  architecture.en.md
  troubleshooting-right-alt.md
scripts/render-readme-diagrams.sh
tests/
```

### Related repositories

- Layout specification SSOT and English-only implementations: [vimkim/colemakp](https://github.com/vimkim/colemakp)
- Windows Korean sibling implementation: [vimkim/colemak-hangul-win](https://github.com/vimkim/colemak-hangul-win)
