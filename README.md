<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/hero-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/hero-light.svg">
    <img src="./assets/readme/hero-light.svg" width="100%" alt="colemak-hangul-linux: Colemak 및 Colemakp와 한글 두벌식을 지원하는 Linux XKB + fcitx5/kime 도구">
  </picture>
</p>

<p align="center"><strong>한국어</strong> · <a href="./README.en.md">English</a></p>

`colemak-hangul-linux`는 [vimkim/colemakp](https://github.com/vimkim/colemakp)의 `spec/colemakp.json` v1.0.0 명세에서 Linux 사용자용 XKB 레이아웃과 한국어 IME(`fcitx5`, `kime`) 설정을 직접 생성합니다. `Colemak` 또는 `Colemakp` 영문 배열에 KS X 5002 두벌식을 짝짓고, `AltGr` 레이어 없이 `Right Alt` 키를 `Hangul` 전환 키로 매핑합니다. OS 무관 레이아웃 명세(SSOT)와 Right Alt 한영 전환이 없는 영문 전용 Linux/Windows 구현은 [vimkim/colemakp](https://github.com/vimkim/colemakp)에서, Windows 한글 자매 구현은 [vimkim/colemak-hangul-win](https://github.com/vimkim/colemak-hangul-win)에서 관리합니다.

## 동작 원리

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/how-it-works-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/how-it-works-light.svg">
    <img src="./assets/readme/how-it-works-light.svg" width="100%" alt="spec/colemakp.json에서 XKB/IME 생성기, libxkbcommon/xkbcomp 검증기, XDG 매니페스트 설치기로 이어지는 데이터 흐름">
  </picture>
</p>

[`spec.py`](./colemak_hangul_linux/spec.py)가 47키 [`spec/colemakp.json`](./spec/colemakp.json)의 94자 아스키 전단사를 검증하면, [`xkb.py`](./colemak_hangul_linux/xkb.py)가 `us(basic)`을 바탕으로 4가지 XKB 변종을 생성합니다(`us(colemak)`과 `AltGr`을 제외해 `<RALT>`와 `<HNGL>`이 수정자 비트 없이 `Hangul`만 내보냅니다). [`fcitx5.py`](./colemak_hangul_linux/fcitx5.py)와 [`kime.py`](./colemak_hangul_linux/kime.py)가 IME 설정을 만들고, [`verify.py`](./colemak_hangul_linux/verify.py)가 `libxkbcommon`과 `xkbcomp`로 헤드리스 검증을 마친 뒤 [`installer.py`](./colemak_hangul_linux/installer.py)가 `manifest.json` 백업과 함께 XDG 경로에 설치합니다.

자세한 아키텍처, 다른 구현 방식(`keyd`/`kanata`, QMK, `xmodmap` 등)과의 장단점 비교, 그리고 알려진 한계는 [설계 배경, 대안 비교 및 한계 (docs/architecture.md)](./docs/architecture.md)를 참고하세요.

## 빠른 시작

`just --choose`로 작업을 골라 실행하거나, `uv`로 바로 검증하고 설치할 수 있습니다.

```sh
just --choose
just check
just install
just uninstall
```

`uv run colemak-hangul-linux` 또는 `./bin/colemak-hangul-linux`로 CLI를 직접 실행할 수도 있습니다.

## 검증 결과

Linux 환경(`uv`, `Python 3.14`, `libxkbcommon`, `xkbcomp`)에서 `just check`로 검증한 결과입니다.

```text
Ran 15 tests in 2.383s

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

## 사용 및 설정

원하는 변종 하나를 기본 레이아웃으로 설치하거나 4가지 변종을 함께 전환해 사용할 수 있습니다.

| 변종 | `colemak-hangul-win` 별칭 | XKB 설명 | 영문 배열 | `CapsLock` |
| --- | --- | --- | --- | --- |
| `colemakp` (기본) | `colemakp-capslock-unmapped` | `English (Colemakp Hangul)` | `colemakp` | 기본 유지 (`Caps_Lock`) |
| `colemak` | `colemak-capslock-unmapped` | `English (Colemak Hangul)` | `colemak` | 기본 유지 (`Caps_Lock`) |
| `colemakp_caps_bksp` | `colemakp-capslock-to-backspace` | `English (Colemakp Hangul, Caps->Bksp)` | `colemakp` | `BackSpace` (`Shift+CapsLock`으로 Caps 토글) |
| `colemak_caps_bksp` | `colemak-capslock-to-backspace` | `English (Colemakp Hangul, Caps->Bksp)` | `colemak` | `BackSpace` (`Shift+CapsLock`으로 Caps 토글) |

### 단축키와 한글 조합

- 영문과 한글 모드 모두에서 `Ctrl+T`나 `Alt+T`(물리 `KeyF`, Colemak `t`)를 누르면 `Ctrl+t`와 `Alt+t`가 그대로 전달됩니다. `fcitx5`는 디스플레이 서버를 `colemak_hangul-*`에 고정하고 `hangul` 항목에는 `colemakp` 변형 기준 13개 숫자/괄호 키(`` `1234567890 `` + `[ ]`)만 Shift 반전한 `colemak_hangul-hangul_colemakp`(또는 `hangul_colemakp_caps_bksp`) 가상 레이아웃을 둡니다(비-`p` `colemak` 변형은 `Layout=us`). `kime`은 `preferred_direct: true` 상태에서 하드웨어 키코드로 두벌식을 처리하며, `colemakp` 변형에서는 `layouts/dubeolsik_colemakp.yaml`을 생성해 한글 모드에서도 같은 13개 키의 Shift 반전을 유지합니다. `fcitx5` 5.1.12 미만 구버전에서는 `customXkbState`의 `Alt` 전달 버그(`fcitx5-hangul#19`)가 있으므로 `uv run colemak-hangul-linux doctor`로 설치 버전을 확인합니다.
- 기본값은 `~/.config/xkb/types/complete`를 건드리지 않는 표준 XKB(`TWO_LEVEL`)입니다. `Ctrl+Digit1`은 말 그대로 `Ctrl+!`로, `Ctrl+BracketLeft`는 `Ctrl+{`로 나갑니다. Windows처럼 `Ctrl+1`과 `Ctrl+[`를 유지하고 싶다면 `--ctrl-preserve` 옵션(`just install-ctrl-preserve`)으로 `COLEMAKP_SWAP` 타입을 켤 수 있습니다.
- 생성된 `fcitx5` 설정은 `[Hotkey/AltTriggerKeys]`를 비워 단독 `Shift` 오동작을 막고, `conf/hangul.conf`에 `WordCommit=False`를 지정해 `살았다` 같은 쌍자음 조합 도중 `살아ㅆ다`로 쪼개지는 현상을 예방합니다.

### 데스크톱 환경별 설정

1. **KDE Plasma (Wayland / X11)** (주 사용 환경): `just install`(또는 `kime` 사용 시 `just install-kime`)을 실행한 뒤 시스템 설정의 키보드 가상 키보드 항목에서 Fcitx 5(또는 `kime`)를 고릅니다. Chromium이나 Electron 앱은 필요에 따라 `--enable-wayland-ime` 플래그를 줍니다.
2. **GNOME (Wayland)**: `fcitx5`(`just install`)를 사용하고 GNOME 설정이나 `fcitx5`에서 `colemak_hangul`을 선택합니다. Mutter는 `zwp_input_method_v2`를 지원하지 않으므로 GNOME Wayland에서는 `kime-wayland`를 쓰지 마세요.
3. **Hyprland (Wayland)**: `~/.config/hypr/hyprland.conf`에 아래 설정을 넣습니다(`kime`을 쓸 때는 `exec-once = kime`으로 바꿉니다).
4. **X11**: `setxkbmap -I"$HOME/.config/xkb" colemak_hangul -variant colemakp`로 바로 적용하거나 `fcitx5`에 그룹 관리를 맡깁니다.

```ini
input {
    kb_layout = colemak_hangul
    kb_variant = colemakp
}
exec-once = fcitx5 -d
```

### 드라이런 및 비파괴 테스트

`$HOME`을 바꾸지 않고 생성 파일만 뽑아보거나 임시 XDG 경로로 설치 과정을 시험할 수 있습니다.

```sh
uv run colemak-hangul-linux generate --out ./generated --variant colemakp --ime both
uv run colemak-hangul-linux install --ime both --config-home /tmp/test-cfg --state-home /tmp/test-state --dry-run
uv run colemak-hangul-linux doctor
```

설치할 때 `fcitx5`가 이미 실행 중이면 종료 시점에 `profile` 파일을 덮어쓸 수 있습니다. `fcitx5-remote -e`로 먼저 종료하거나 `--stop-fcitx5` 옵션을 함께 넘기세요.

### 실앱 스모크 체크리스트

- `Right Alt` 한 번으로 창 메뉴바가 열리지 않고 영문과 한글이 전환되는지 확인합니다.
- `살았다`, `좋아졌다`, `깎았다`, `닭이`를 입력했을 때 `살아ㅆ다`로 분리되지 않고 조합되는지 확인합니다.
- 영문과 한글 모드 모두에서 `Ctrl+T`(물리 `KeyF`)와 `Alt+T`가 작동하는지 확인합니다.
- `Digit1`이 `!`, `Shift+Digit1`이 `1`, `BracketLeft`가 `{`, `Shift+BracketLeft`가 `[`, `Ctrl+Digit1`이 `Ctrl+!`로 동작하는지 확인합니다.

## 개발 및 라이선스

```text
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
scripts/render-readme-diagrams.sh
tests/
```

테스트, XKB 검증, 다이어그램 재생성 명령은 다음과 같습니다.

```sh
just check
just readme-diagrams
```

- 자판 배열 단일 명세(SSOT) 및 영문 전용 구현: [vimkim/colemakp](https://github.com/vimkim/colemakp)
- Windows 한글 자매 구현: [vimkim/colemak-hangul-win](https://github.com/vimkim/colemak-hangul-win)
