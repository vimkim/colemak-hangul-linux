<p align="center"><a href="./architecture.md">한국어</a> · <strong>English</strong></p>

# colemak-hangul-linux Architecture, Alternatives, and Limitations

## 1. Overview

`colemak-hangul-linux` is **not** a runtime key-interception daemon or kernel driver.
It is an offline config generator, headless verifier, and XDG installer that reads the vendored [spec/colemakp.json](../spec/colemakp.json) v1.0.0 specification and produces native configuration files for Linux's standard input stack (user XKB + `fcitx5` or `kime`).

Once installed, no `colemak-hangul-linux` process stays running in the background. All live key translation and Hangul composition are handled natively by XKB and the chosen IME.

---

## 2. How It Works (Linux Input Pipeline)

Key events on a Linux desktop flow through **Hardware Keycode (evdev) -> XKB (keysym lookup) -> IME (`fcitx5` / `kime`) -> Application**. `colemak-hangul-linux` configures both the **XKB** and **IME** layers so three requirements hold simultaneously:

1. English input uses `Colemak` or `Colemakp`, and `Right Alt` toggles Hangul/English cleanly without triggering window menu bars.
2. Hangul mode uses **KS X 5002 Dubeolsik on physical QWERTY key positions**.
3. Modifier shortcuts (`Ctrl+T`, `Alt+T`, etc.) remain in **Colemak positions (physical `KeyF`)** even while Hangul mode is active.

```mermaid
flowchart LR
    HW["Physical Keyboard (evdev keycodes)"] --> XKB["XKB (~/.config/xkb/symbols/colemak_hangul)"]
    XKB -->|"RALT / HNGL -> Hangul (zero modifier bits)"| IME["IME (fcitx5 or kime)"]
    XKB -->|"Password fields / IME inactive (direct)"| APP["Application"]
    IME -->|"Latin mode: pass XKB output through"| APP
    IME -->|"Hangul mode + text keys: physical Dubeolsik"| APP
    IME -->|"Hangul mode + Ctrl/Alt chords: OS XKB (Colemak)"| APP
```

### 2.1 XKB Layer ([`colemak_hangul_linux/xkb.py`](../colemak_hangul_linux/xkb.py))

- **Built on `us(basic)` rather than `us(colemak)`**: Standard `us(colemak)` binds `Right Alt` to `AltGr` (`ISO_Level3_Shift`). `colemak-hangul-linux` includes `us(basic)`, overwrites all 47 keys from the spec, and maps `<RALT>` and `<HNGL>` with `type[Group1] = "ONE_LEVEL"` and `symbols[Group1] = [ Hangul ]`. Because zero modifier bits (`Mod1`/`Mod5`) are emitted, `Right Alt` toggles Hangul without leaking Alt or opening window menus.
- **Four variants + picker metadata**: Emits `colemakp`, `colemak`, `colemakp_caps_bksp`, and `colemak_caps_bksp` in `symbols/colemak_hangul`, paired with `rules/evdev.xml` so KDE, GNOME, and `fcitx5` pickers discover them.
- **`CapsLock -> BackSpace` variants**: Replaces `<CAPS>` with `type[Group1] = "TWO_LEVEL"`, `symbols[Group1] = [ BackSpace, Caps_Lock ]`, and `actions[Group1] = [ NoAction(), LockMods(modifiers=Lock) ]` so bare `CapsLock` acts as `BackSpace` while `Shift+CapsLock` toggles `Lock`.
- **Opt-in `--ctrl-preserve` (`COLEMAKP_SWAP`)**: `colemakp` swaps base and shift on 13 `colemakp_swap` keys (the number row and `[`/`]`). Under standard `TWO_LEVEL`, `Ctrl+Digit1` emits `Ctrl+!`. Passing `--ctrl-preserve` adds `types/colemak_hangul` (`COLEMAKP_SWAP`) and `types/complete`, inverting Level1/Level2 back when `Control` or `Mod1` is depressed (`Ctrl+1`, `Ctrl+[`) while preserving modifier bits via `preserve[...]`.

### 2.2 IME Layer: Physical Dubeolsik + Colemak Shortcuts

- **`fcitx5` ([`colemak_hangul_linux/fcitx5.py`](../colemak_hangul_linux/fcitx5.py))**:
  - `profile` keeps the OS `Default Layout` and `Items/0` pinned to `colemak_hangul-<variant>`, while setting `Items/1` (`hangul`) to `colemak_hangul-hangul_colemakp` (or `hangul_colemakp_caps_bksp`) for `colemakp` variants and `us` for non-`p` `colemak` variants.
  - As a result, Latin input and shortcuts (`Ctrl+T`, `Alt+T`) follow the OS XKB layout (Colemak), `fcitx5-hangul` composes Dubeolsik on standard physical positions, and the 13 `colemakp_swap` keys (`` `1234567890 `` and `[ ]`) stay Shift-inverted in Hangul mode for `colemakp` variants.
  - `config` sets `[Hotkey/TriggerKeys]` to `0=Hangul` and clears `[Hotkey/AltTriggerKeys]` (preventing bare `Shift` interference), while `conf/hangul.conf` sets `WordCommit=False` to prevent twin-jamo syllable splits such as `살아ㅆ다`.
- **`kime` ([`colemak_hangul_linux/kime.py`](../colemak_hangul_linux/kime.py))**:
  - `engine.latin.preferred_direct: true` passes XKB output directly in Latin mode.
  - In Hangul mode, `kime` reads hardware evdev keycodes directly (`word_commit: false`, `ComposeChoseongSsang`, `TreatJongseongAsChoseong`). For `colemakp` variants it generates `layouts/dubeolsik_colemakp.yaml` (`hangul.layout: dubeolsik_colemakp`) to match the 13 `colemakp_swap` Shift inversions; non-`p` `colemak` variants keep built-in `dubeolsik`.

### 2.3 Headless Verification and Safe XDG Installation ([`verify.py`](../colemak_hangul_linux/verify.py), [`installer.py`](../colemak_hangul_linux/installer.py))

- **`verify.py`**: Loads `libxkbcommon.so.0` via `ctypes` and tests all four variants across all 47 keys (base, shift, CapsLock), 17 `colemak` shortcuts (`Ctrl`/`Alt`), 13 `colemakp_swap` shortcuts (`Ctrl`/`Alt`/`Ctrl+Shift`), `<RALT>` zero-modifier leak (`eff == 0`), `<LALT>` `Mod1`, `CapsLock`/`Shift+CapsLock` state transitions, and `xkbcomp` compilation.
- **`installer.py`**: Writes exclusively under `$XDG_CONFIG_HOME` (`~/.config`), backs up pre-existing non-managed files to `$XDG_STATE_HOME/colemak-hangul-linux/backups/<timestamp>/`, and tracks them in `manifest.json` for clean `uninstall` rollback.

---

## 3. Why This Design: Comparison Against Alternatives

Comparing six common ways to pair a custom English layout with Korean Dubeolsik on Linux highlights why this architecture was chosen:

| Approach | Layer | Root required | Wayland / X11 | Dubeolsik positions preserved | Colemak shortcuts in Hangul | Password prompts / TTY & Greeter | Update safety | Key pros & cons |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Current design: User XDG XKB + IME (`fcitx5`/`kime`)** | User XKB + IME config | No | Both (requires DE/compositor activation) | Yes (`Layout=us` / hardware keycodes) | Yes | Password prompts OK / TTY & greeter not covered | High (`~/.config` isolated) | Uses standard Linux stack, zero background daemon, safe rollback. No Tap-Hold/homerow mods; subject to DE/IME quirks |
| **Kernel/evdev remapper (`keyd` / `kanata` / `interception-tools`)** | Kernel `uinput` | Yes (system daemon) | Display-server agnostic (includes TTY) | **Conflicts** (remapping to Colemak scrambles Dubeolsik positions) | Yes | Covers all | High (separate service) | Works in TTY/greeter and supports Tap-Hold/layers, but tracking per-window Hangul/Latin IME state reliably on Wayland to auto-switch layers is fragile |
| **Keyboard firmware (`QMK` / `VIA` / `ZMK`)** | USB/BLE HID firmware | No | Display-server agnostic | **Conflicts** (host receives Colemak scancodes, breaking Dubeolsik) | Yes | Covers all | Permanent (onboard) | Portable across OSes with full Tap-Hold support, but requires programmable hardware and breaks Dubeolsik unless host IME state is synced back to the keyboard |
| **IME-only layout (`fcitx5` / `kime` internal)** | Inside IME engine | No | Depends on IME protocol | Yes | Depends on IME | **Reverts to QWERTY in password fields** / no TTY | High | `fcitx5` relies on XKB for Latin anyway and `kime` lacks a built-in `colemakp` layout; any context where the IME is disabled drops back to QWERTY |
| **Direct system XKB edit (`/usr/share/X11/xkb/`)** | System XKB database | Yes (`sudo`) | Both | Yes (with IME) | Yes | Covers login greeter / not TTY | **Fragile** (overwritten by `xkeyboard-config` updates) | Works system-wide, including login screens, but package upgrades silently overwrite or conflict with edits |
| **`xmodmap` remapping** | X11 client protocol | No | **X11 only (no Wayland)** | Frequently breaks with IMEs | Unstable | Resets on device replug / layout switch | Low (legacy) | Does not work on Wayland and resets easily even on X11 |

### When to Consider an Alternative

- **You need Colemak in Linux TTYs or login greeters (SDDM/GDM)**: Consider `keyd` or `kanata` if you work primarily in English or are willing to script IME state synchronization.
- **You rely on Tap-Hold / Homerow Mods**: `QMK` or `kanata` is required, along with a strategy to keep physical QWERTY scancodes intact during Hangul mode.
- **You do not use Korean IMEs or require Sebeolsik / `AltGr` European accents**: Standard `us(colemak)` or dedicated IME layouts are simpler.

---

## 4. Detailed Limitations and Trade-offs

### 4.1 `--ctrl-preserve` `types/complete` Override and Per-App Variance

- **Default behavior (`ctrl_preserve=False`)**: Standard XKB `TWO_LEVEL` is preserved, so `Digit1` emits `!`/`1` and `BracketLeft` emits `{`/`[`, meaning `Ctrl+Digit1` emits `Ctrl+!` and `Ctrl+BracketLeft` emits `Ctrl+{` (unlike the Windows sibling `colemak-hangul-win`, which preserves `Ctrl+1` and `Ctrl+[`).
- **Opt-in `--ctrl-preserve` trade-offs**:
  - Writes `~/.config/xkb/types/complete` with a static include list (`basic`, `mousekeys`, `pc`, `iso9995`, `level5`, `extra`, `numpad`, `colemak_hangul`) to avoid recursive self-inclusion ([`xkb.py`](../colemak_hangul_linux/xkb.py#L242-L256)). If a future `xkeyboard-config` release adds new type files to system `types/complete`, this user override can fall out of sync.
  - Applications that bind shortcuts by raw physical keycode rather than XKB keysym (certain games, VMs, or browser/Electron bindings) may ignore `COLEMAKP_SWAP`.

### 4.2 Desktop Environment, Compositor, and IME Fragmentation (Plus Non-GUI Sessions)

- **No automatic DE activation**: `colemak-hangul-linux install` writes XDG config files only; selecting the layout or IME still happens in KDE Plasma (System Settings -> Virtual Keyboard), GNOME Settings, Hyprland (`hyprland.conf`), or X11 (`setxkbmap -I"$HOME/.config/xkb"`).
- **No `kime-wayland` on GNOME Wayland**: GNOME Mutter does not implement `zwp_input_method_v2`, so GNOME Wayland users must use `fcitx5` ([`doctor.py`](../colemak_hangul_linux/doctor.py#L101-L104)).
- **Older `fcitx5` (`< 5.1.12`) `Alt+key` bug**: Older releases mishandle `Alt+key` under `customXkbState` (`fcitx5-hangul#19`), which `colemak-hangul-linux doctor` warns about ([`doctor.py`](../colemak_hangul_linux/doctor.py#L94-L99)).
- **Chromium/Electron Wayland flag**: Chromium- and Electron-based apps on Wayland often need `--enable-wayland-ime` for reliable IME attachment.
- **No TTY or display-manager greeter support**: `~/.config/xkb` loads only inside a logged-in graphical user session, not on Linux TTY virtual consoles (`Ctrl+Alt+F3`) or SDDM/GDM login prompts.

### 4.3 Non-Merging IME Config Overwrites and Running `fcitx5` Race

- **Template overwrites instead of merging**: [`fcitx5.py`](../colemak_hangul_linux/fcitx5.py) and [`kime.py`](../colemak_hangul_linux/kime.py) overwrite `fcitx5/profile`, `fcitx5/config`, `fcitx5/conf/hangul.conf`, and `kime/config.yaml` from templates rather than merging into existing configs. Originals are backed up via `manifest.json` for `uninstall`, but users with additional IMEs (e.g., Japanese Mozc, Chinese) or custom hotkeys/addons must merge those manually.
- **Running `fcitx5` overwrite hazard**: Because `fcitx5` writes its in-memory `profile` back to disk on exit, installing while `fcitx5` is running can revert `~/.config/fcitx5/profile`. Stop it cleanly first with `fcitx5-remote -e` or pass `--stop-fcitx5` ([`installer.py`](../colemak_hangul_linux/installer.py#L217-L233)).

### 4.4 Fixed Layout and Scope Constraints

- **Strict ANSI-104 47-key bijection**: [`spec.py`](../colemak_hangul_linux/spec.py) enforces a 47-key, 94-printable-ASCII bijection with `altgr=null`. ISO-105 extra keys (`<LSGT>`), Sebeolsik Korean layouts, and `AltGr`/dead-key accented Latin layouts are out of scope.
- **`shortcut_mapping: "qwerty"` unimplemented**: Although `spec/colemakp.json` declares `extensions.shortcut_mapping` options `["colemak", "qwerty"]`, `colemak-hangul-linux` currently implements Colemak-positional shortcuts only.

### 4.5 Boundary of Automated Verification (XKB vs. Live Hangul E2E)

- `just check` and `colemak-hangul-linux verify` thoroughly verify the XKB layer headlessly via `libxkbcommon` and `xkbcomp` (keysyms, consumed modifiers, zero-mod `Right Alt`, `CapsLock` state machine).
- Live Hangul preedit/commit behavior inside GTK, Qt, Electron, and terminal apps (`살았다` composition without `살아ㅆ다` splits, Hangul-mode shortcuts) is **not** automated in CI and must be verified with the manual smoke checklist.

### 4.6 Double-Mapping Conflict with Hardware or Kernel Remappers

- `colemak-hangul-linux` assumes the physical keyboard sends standard ANSI QWERTY scancodes. Enabling Colemak simultaneously in QMK/VIA/ZMK firmware or `keyd`/`kanata` will double-remap English letters and break Dubeolsik positions.

---

## 5. Code Map

| File | Responsibility |
| --- | --- |
| [`spec/colemakp.json`](../spec/colemakp.json) | Vendored 47-key ANSI-104 SSOT v1.0.0 |
| [`colemak_hangul_linux/spec.py`](../colemak_hangul_linux/spec.py) | Spec loader and 94-ASCII bijection validator |
| [`colemak_hangul_linux/xkb.py`](../colemak_hangul_linux/xkb.py) | 4-variant `symbols/colemak_hangul`, `rules/evdev.xml`, opt-in `types/colemak_hangul` & `types/complete` |
| [`colemak_hangul_linux/fcitx5.py`](../colemak_hangul_linux/fcitx5.py) | `fcitx5` `profile`, `config`, and `conf/hangul.conf` generator |
| [`colemak_hangul_linux/kime.py`](../colemak_hangul_linux/kime.py) | `kime` `config.yaml` and `layouts/dubeolsik_colemakp.yaml` generator |
| [`colemak_hangul_linux/verify.py`](../colemak_hangul_linux/verify.py) | Headless `libxkbcommon` + `xkbcomp` verifier |
| [`colemak_hangul_linux/doctor.py`](../colemak_hangul_linux/doctor.py) | Session, DE, IME version, env, and anti-split diagnostics |
| [`colemak_hangul_linux/installer.py`](../colemak_hangul_linux/installer.py) | XDG installer/uninstaller with `manifest.json` backups |
| [`colemak_hangul_linux/cli.py`](../colemak_hangul_linux/cli.py) | CLI entrypoint (`keymap`, `generate`, `verify`, `install`, `uninstall`, `doctor`) |
