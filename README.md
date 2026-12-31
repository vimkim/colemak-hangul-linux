<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/hero-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/hero-light.svg">
    <img src="./assets/readme/hero-light.svg" width="100%" alt="colemak-hangul-linux: Colemak 및 Colemakp와 한글 두벌식을 지원하는 Linux XKB + fcitx5/kime 도구">
  </picture>
</p>

<p align="center"><strong>한국어</strong> · <a href="./README.en.md">English</a></p>

Linux에서 영문은 `Colemak` 또는 `Colemakp`로, 한글은 두벌식으로 쓰고 `Right Alt` 키 한 번으로 한영을 전환하도록 설정해 주는 도구입니다. `fcitx5`와 `kime`를 모두 지원하며, 관리자 권한(`root`)이나 시스템 파일 수정 없이 홈 폴더(`$HOME`) 안에서만 안전하게 설치됩니다. 기존 설정은 자동으로 백업하므로 나중에 삭제하면 원래 상태로 복구됩니다.

## 만든 배경

Linux에서 Colemak/Colemakp과 두벌식 한글을 함께 쓰면 기본 `us(colemak)` 레이아웃이 `Right Alt`를 `AltGr`로 바꿔 버려 한영 전환과 단축키가 엉키기 쉽습니다. 이 저장소는 2015년부터 MSKLC 1.4와 날개셋 조합으로 `colemakp`를 써 오다 2026년 12월 Windows 버그를 계기로 [vimkim/colemak-hangul-win](https://github.com/vimkim/colemak-hangul-win)을 직접 만든 제작자가, 같은 키 배열과 한영 전환 경험을 Linux에서도 그대로 쓰기 위해 만든 자매 프로젝트입니다.

제작자(vimkim)는 Ubuntu, Rocky Linux, Fedora, Arch Linux 등 여러 배포판과 데스크톱 환경(DE)에서 Linux를 매일 써 오며 `fcitx`, `kime` 등 다양한 입력기와 사투를 벌여 왔습니다. 때로는 `/usr/share/X11/xkb/symbols/us` 파일을 `sudo`로 직접 편집해 개조해서 쓰기도 했으나, AI의 도움을 받아 시스템 파일을 건드리지 않는 최적의 설정 방법을 찾아내어 이 도구로 정리했습니다.

Windows와 Linux 실사용을 바탕으로 오픈소스로 유지보수하고 있으며, 버그 제보나 기능 개선 요청은 [GitHub Issues](https://github.com/vimkim/colemak-hangul-linux/issues)에 남겨 주세요.

## 나에게 맞는 옵션 고르기

설치 전에 아래 4가지만 고르면 됩니다. 처음 쓰는 분은 기본값(`colemakp` + `fcitx5`)으로 시작하면 됩니다.

1. **영문 배열**: `Colemak` 또는 `Colemakp`. `Colemakp`는 숫자열(`` `1234567890 ``)과 `[ ]` 총 13개 키의 `Shift` 입력을 서로 뒤집어 기호를 바로 입력합니다. `1` 키를 그냥 누르면 `!`가, `Shift+1`을 누르면 `1`이 나옵니다. 한글 입력 중에도 같은 규칙이 적용됩니다.
2. **`CapsLock` 키**: 그대로 두기(기본) 또는 `BackSpace`로 바꾸기(`_caps_bksp`). `BackSpace`로 바꿔도 `Shift+CapsLock`을 누르면 대소문자 잠금이 켜지고 꺼집니다.
3. **한글 입력기(IME)**:
   - `fcitx5` (기본 추천): Ubuntu, Arch, KDE Plasma, GNOME, Hyprland에서 가장 무난합니다.
   - `kime`: Rust로 만든 가벼운 입력기입니다. GNOME Wayland에서는 동작하지 않습니다.
   - `both`: 두 입력기 설정을 함께 만듭니다. (입력기 설정 없이 키보드 배열만 설치하려면 CLI에서 `--ime xkb-only`를 고를 수 있습니다.)
4. **`--ctrl-preserve` (선택)**:
   - 기본값(끄기): 표준 XKB 방식입니다. `Ctrl+1`을 누르면 `Ctrl+!`, `Ctrl+[`을 누르면 `Ctrl+{`로 전달됩니다.
   - 켜기(`--ctrl-preserve`): `COLEMAKP_SWAP` 타입을 추가해 브라우저 탭 전환(`Ctrl+1`)이나 Vim ESC(`Ctrl+[`)처럼 물리 키 기준 단축키를 유지합니다.

| 변종 (`--variant`) | Windows 별칭 (`colemak-hangul-win`) | XKB 표시 이름 | 영문 배열 | `CapsLock` 동작 | 추천 대상 |
| --- | --- | --- | --- | --- | --- |
| `colemakp` (기본) | `colemakp-capslock-unmapped` | `English (Colemakp Hangul)` | `Colemakp` | 기본 유지 (`Caps_Lock`) | 숫자열 기호를 바로 쓰고 `CapsLock`을 유지하려는 분 |
| `colemak` | `colemak-capslock-unmapped` | `English (Colemak Hangul)` | `Colemak` | 기본 유지 (`Caps_Lock`) | 일반 Colemak과 한글 두벌식만 깔끔하게 쓰려는 분 |
| `colemakp_caps_bksp` | `colemakp-capslock-to-backspace` | `English (Colemakp Hangul, Caps->Bksp)` | `Colemakp` | `BackSpace` (`Shift+CapsLock`으로 Caps 토글) | `Colemakp`에 `CapsLock -> BackSpace`까지 쓰고 싶은 분 |
| `colemak_caps_bksp` | `colemak-capslock-to-backspace` | `English (Colemak Hangul, Caps->Bksp)` | `Colemak` | `BackSpace` (`Shift+CapsLock`으로 Caps 토글) | 일반 Colemak에 `CapsLock -> BackSpace`를 쓰고 싶은 분 |

## 설치 방법

### 준비물

- `git`
- `uv` (Python 패키지/실행 도구)
- `fcitx5`와 `fcitx5-hangul` (또는 `kime`)
- `just` (선택: 아래의 짧은 명령을 쓰지 않고 `uv run colemak-hangul-linux`를 직접 실행해도 됩니다)

### 설치 단계

1. 저장소를 내려받고 폴더로 이동합니다.

   ```sh
   git clone https://github.com/vimkim/colemak-hangul-linux.git
   cd colemak-hangul-linux
   ```

2. 기본값(`colemakp` + `fcitx5`)으로 설치합니다.

   ```sh
   just install
   ```

   다른 변종이나 입력기를 고를 때는 아래 `just` 명령 중 하나를 실행합니다.

   ```sh
   just install-colemak
   just install-kime
   just install-colemakp-caps-bksp
   just install-colemak-caps-bksp
   just install-both
   just install-ctrl-preserve
   ```

   `just`가 없거나 옵션을 직접 조합하려면(예: `colemakp_caps_bksp` + `kime`, 또는 `--ctrl-preserve` + `--stop-fcitx5`) CLI를 직접 실행합니다.

   ```sh
   uv run colemak-hangul-linux install --variant colemakp --ime fcitx5
   uv run colemak-hangul-linux install --variant colemakp_caps_bksp --ime kime
   uv run colemak-hangul-linux install --variant colemakp --ime fcitx5 --ctrl-preserve --stop-fcitx5
   ```

**주의:** `fcitx5`가 이미 실행 중이면 종료할 때 메모리에 있던 `profile`을 디스크에 다시 덮어쓸 수 있습니다. 설치 전에 `fcitx5-remote -e`로 먼저 종료하거나 `--stop-fcitx5` 옵션을 함께 넘기세요. 설치기는 기존 `fcitx5/profile`, `fcitx5/config`, `fcitx5/conf/hangul.conf`, `kime/config.yaml`을 병합하지 않고 새 템플릿으로 교체하며, 원본은 자동으로 백업합니다.

### 데스크톱별 활성화

설치 후 사용 중인 데스크톱 환경에서 입력기나 키보드 배열을 한 번 선택해 주어야 적용됩니다.

- **KDE Plasma (Wayland / X11)**: 시스템 설정 -> 키보드 -> 가상 키보드에서 Fcitx 5(또는 `kime`)를 고릅니다. Chromium/Electron 앱에서 한글이 붙지 않으면 `--enable-wayland-ime` 플래그를 추가하세요.
- **GNOME (Wayland)**: `fcitx5`(`just install`)를 쓰고 설정이나 `fcitx5`에서 `colemak_hangul`을 선택합니다. Mutter는 `zwp_input_method_v2`를 지원하지 않으므로 GNOME Wayland에서는 `kime-wayland`를 쓰지 마세요.
- **Hyprland (Wayland)**: `~/.config/hypr/hyprland.conf`에 아래 설정을 넣습니다(`kime`을 쓸 때는 `exec-once = kime`으로 바꿉니다).
- **X11**: `setxkbmap -I"$HOME/.config/xkb" colemak_hangul -variant colemakp`로 바로 적용하거나 `fcitx5`에 그룹 관리를 맡깁니다.

```ini
input {
    kb_layout = colemak_hangul
    kb_variant = colemakp
}
exec-once = fcitx5 -d
```

## 사용 팁과 삭제 방법

### 일상 사용과 빠른 확인 체크리스트

설치 뒤 아무 입력창에서나 아래 4가지를 눌러 확인해 보세요.

- `Right Alt` 한 번으로 창 메뉴바가 열리지 않고 영문과 한글이 전환되는지 확인합니다.
- `살았다`, `좋아졌다`, `깎았다`, `닭이`를 쳤을 때 `살아ㅆ다`처럼 쪼개지지 않고 조합되는지 확인합니다. (생성된 `fcitx5` 설정은 `[Hotkey/AltTriggerKeys]`를 비워 단독 `Shift` 오동작을 막고, `conf/hangul.conf`에 `WordCommit=False`를 지정합니다.)
- 영문과 한글 모드 모두에서 `Ctrl+T`(물리 `KeyF`)와 `Alt+T`가 잘 동작하는지 확인합니다. (`fcitx5` 5.1.12 미만에서는 한글 모드 `Alt` 전달 버그인 `fcitx5-hangul#19`가 있을 수 있습니다.)
- `Colemakp` 기준으로 `Digit1`은 `!`, `Shift+Digit1`은 `1`, `BracketLeft`는 `{`, `Shift+BracketLeft`는 `[`가 나오는지 확인합니다. (`Ctrl+Digit1`은 기본값에서 `Ctrl+!`, `--ctrl-preserve`를 켜면 `Ctrl+1`입니다.)

`Right Alt` 한영 전환이 안 되거나 창 메뉴가 열리거나 KDE/IME 설정이 반영되지 않을 때는 [`docs/troubleshooting-right-alt.md`](./docs/troubleshooting-right-alt.md)를 참고하세요.

### 미리 보기와 환경 진단

`$HOME`을 건드리지 않고 생성될 파일을 미리 뽑아보거나 임시 폴더에 드라이런 설치를 해볼 수 있습니다. `doctor`는 세션 종류, `fcitx5` 버전, 설치 상태를 점검합니다.

```sh
uv run colemak-hangul-linux generate --out ./generated --variant colemakp --ime both
uv run colemak-hangul-linux install --ime both --config-home /tmp/test-cfg --state-home /tmp/test-state --dry-run
uv run colemak-hangul-linux doctor
```

### 삭제 방법

아래 명령으로 `colemak-hangul-linux`가 설치한 파일을 지우고 백업해 둔 기존 설정을 원래대로 복구합니다.

```sh
just uninstall
uv run colemak-hangul-linux uninstall --ime all
```

백업 파일과 목록은 `~/.local/state/colemak-hangul-linux/manifest.json` 및 `backups/` 아래에 저장됩니다.

## 동작 구조

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/how-it-works-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/how-it-works-light.svg">
    <img src="./assets/readme/how-it-works-light.svg" width="100%" alt="spec/colemakp.json에서 XKB/IME 생성기, libxkbcommon/xkbcomp 검증기, XDG 매니페스트 설치기로 이어지는 데이터 흐름">
  </picture>
</p>

[`spec.py`](./colemak_hangul_linux/spec.py)가 47키 [`spec/colemakp.json`](./spec/colemakp.json)의 94자 아스키 전단사를 검증하면, [`xkb.py`](./colemak_hangul_linux/xkb.py)가 `us(basic)`을 바탕으로 4가지 영문 변종과 2가지 한글 보조 변종을 생성합니다. 배포판 기본 `us(colemak)`과 `AltGr`을 제외해 `<RALT>`와 `<HNGL>`이 수정자 비트 없이 `Hangul`만 내보냅니다.

- **`fcitx5` ([`fcitx5.py`](./colemak_hangul_linux/fcitx5.py))**: 디스플레이 서버 레이아웃은 `colemak_hangul-<variant>`로 고정해 단축키를 Colemak 위치에 맞추고, `hangul` 항목에는 `colemakp` 변형 시 13개 숫자/괄호 키만 반전한 `hangul_colemakp`(또는 `hangul_colemakp_caps_bksp`)를 지정합니다. 일반 `colemak` 변형은 `Layout=us`를 씁니다.
- **`kime` ([`kime.py`](./colemak_hangul_linux/kime.py))**: `preferred_direct: true`로 영문 입력을 XKB에 그대로 통과시키고, 한글 모드에서는 하드웨어 키코드로 두벌식을 처리합니다. `colemakp` 변형에는 `layouts/dubeolsik_colemakp.yaml`을 생성해 같은 13개 키의 `Shift` 반전을 유지합니다.
- **옵트인 `--ctrl-preserve`**: 표준 XKB(`TWO_LEVEL`) 대신 `~/.config/xkb/types/colemak_hangul`과 `types/complete`에 `COLEMAKP_SWAP` 타입을 추가해 `Ctrl+1`, `Ctrl+[`를 유지합니다.
- **검증과 설치**: [`verify.py`](./colemak_hangul_linux/verify.py)가 `libxkbcommon`과 `xkbcomp`로 헤드리스 검증을 수행하고, [`installer.py`](./colemak_hangul_linux/installer.py)가 `manifest.json` 백업과 함께 XDG 경로에 설치합니다.

아키텍처 세부 내용, 다른 구현 방식(`keyd`/`kanata`, QMK, `xmodmap`)과의 비교, 알려진 한계는 [설계 배경, 대안 비교 및 한계 (docs/architecture.md)](./docs/architecture.md)에서 확인할 수 있습니다.

## 개발 및 검증

주요 개발 명령입니다.

```sh
just --choose
just check
just verify
just verify-ctrl-preserve
just keymap
just readme-diagrams
```

Linux 환경(`uv`, `Python 3.14`, `libxkbcommon`, `xkbcomp`)에서 `just check`를 실행한 검증 결과입니다.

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

### 저장소 구조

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

### 관련 저장소

- 자판 배열 단일 명세(SSOT) 및 영문 전용 구현: [vimkim/colemakp](https://github.com/vimkim/colemakp)
- Windows 한글 자매 구현: [vimkim/colemak-hangul-win](https://github.com/vimkim/colemak-hangul-win)
