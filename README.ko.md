<p align="center"><a href="./README.md">English</a> · <strong>한국어</strong></p>

# Colemak KRL

`colemak-krl`은 [vimkim/colemakp](https://github.com/vimkim/colemakp) 명세(`spec/colemakp.json` v1.0.0)를 Linux에서 구현한 XKB + 한국어 IME(`fcitx5` / `kime`) 도구입니다. `Right Alt`가 `AltGr` 충돌 없이 `Hangul`로 동작하는 4가지 `colemak` / `colemakp` XKB 변종과 `fcitx5`(`fcitx5-hangul`) / `kime` 설정을 생성하고, `libxkbcommon` · `xkbcomp`로 자동 검증하며, 기존 설정을 백업·복원하는 XDG 설치/제거 CLI를 제공합니다.

## 동작 원리

1. **표준 XKB 레이아웃 (`~/.config/xkb/symbols/colemak_krl`)**: [`spec/colemakp.json`](./spec/colemakp.json) SSOT에서 47키를 직접 생성하며, `us(colemak)`(`level3(ralt_switch)` 포함) 대신 `us(basic)`을 상속합니다. `<RALT>`와 `<HNGL>`을 `ONE_LEVEL` `Hangul`로 매핑해 `Right Alt`가 `AltGr`이나 앱 메뉴바 포커스 없이 한/영 전환만 수행하고, `<LALT>`는 `Alt_L`로 유지합니다.
2. **1순위 IME — `fcitx5` + `fcitx5-hangul`**: 디스플레이 서버 레이아웃을 `colemak_krl-*`로 고정하고 `hangul` 입력기 항목에만 가상 `Layout=us`를 지정합니다. 영문 ↔ 한글 2-상태 전환을 유지하면서 한글 모드에서도 `Ctrl+T` / `Alt+T`가 Colemak 위치로 동작합니다.
3. **2순위 IME — `kime`**: `latin.preferred_direct: true`(영문 및 `Ctrl`/`Alt`/`Super` 단축키를 XKB로 패스스루)와 `hangul.layout: dubeolsik`(하드웨어 키코드 직접 처리), `AltR`/`Hangul` 토글을 설정합니다.

## 변종 (Variants)

| 변종 | `colemak-krw` 별칭 | XKB 설명 | 영문 배열 | `CapsLock` |
| --- | --- | --- | --- | --- |
| `colemakp` *(기본)* | `colemakp-capslock-unmapped` | `English (Colemakp KRL)` | `colemakp` | 기본 유지 (`Caps_Lock`) |
| `colemak` | `colemak-capslock-unmapped` | `English (Colemak KRL)` | `colemak` | 기본 유지 (`Caps_Lock`) |
| `colemakp_caps_bksp` | `colemakp-capslock-to-backspace` | `English (Colemakp KRL, Caps->Bksp)` | `colemakp` | `BackSpace` (`Shift+CapsLock`으로 Caps 토글) |
| `colemak_caps_bksp` | `colemak-capslock-to-backspace` | `English (Colemak KRL, Caps->Bksp)` | `colemak` | `BackSpace` (`Shift+CapsLock`으로 Caps 토글) |

## 단축키 및 한글 조합 안전장치

- **영문·한글 모드 모두 `Ctrl+T` / `Alt+T` 유지**: 물리 `KeyF`(Colemak `t`) + `Ctrl` 또는 `Alt` 입력 시 두 모드 모두 `Ctrl+t` / `Alt+t`로 전달됩니다. (`fcitx5` 5.1.12 미만 구버전의 `Alt` 누수 이슈 `fcitx5-hangul#19` 여부는 `colemak-krl doctor`가 점검합니다.)
- **기본값은 단순 표준 XKB (`Ctrl+!` → `Ctrl+!`)**: `~/.config/xkb/types/complete`를 덮어쓰지 않으므로 DE/컴포지터 호환성 위험이 없습니다. `Ctrl+Digit1`은 말 그대로 `Ctrl+!`, `Ctrl+BracketLeft`는 `Ctrl+{`로 동작하며, Windows처럼 `Ctrl+1` / `Ctrl+[`를 유지하고 싶을 때만 `--ctrl-preserve`(`just install-ctrl-preserve`)로 켤 수 있습니다.
- **`살아ㅆ` 분리 방지**: 생성되는 `fcitx5` 설정에서 `[Hotkey/AltTriggerKeys]`를 비워 단독 `Shift` 오인식을 막고, `conf/hangul.conf`의 `WordCommit=False`로 쌍자음 조합 중 조기 커밋을 방지합니다.

## 데스크톱 환경별 적용 방법

1. **KDE Plasma (Wayland / X11)** *(권장)*:
   - `just install` (또는 `kime` 사용 시 `just install-kime`) 실행.
   - **시스템 설정 → 키보드 → 가상 키보드**에서 **Fcitx 5**(또는 `kime`) 선택.
   - Plasma Wayland에서 Electron/Chromium(VS Code 등)은 `--enable-wayland-ime` 플래그 사용을 권장합니다.
2. **GNOME (Wayland)**:
   - **`fcitx5`** (`just install`)를 사용하세요. Mutter는 `zwp_input_method_v2`를 지원하지 않으므로 `kime-wayland`가 네이티브 동작하지 않습니다.
   - GNOME 설정 또는 `fcitx5`에서 `colemak_krl` 레이아웃을 선택합니다.
3. **Hyprland (Wayland)**:
   - `~/.config/hypr/hyprland.conf`에 아래를 추가합니다:
     ```ini
     input {
         kb_layout = colemak_krl
         kb_variant = colemakp
     }
     exec-once = fcitx5 -d
     ```
   - (`kime` 사용 시 `exec-once = kime`로 대체 가능)
4. **X11**:
   - `setxkbmap -I"$HOME/.config/xkb" colemak_krl -variant colemakp`로 직접 로드하거나 `fcitx5`에 맡깁니다.

## 빠른 시작

`just --choose`로 대화형 실행하거나 `uv` / `./bin/colemak-krl`로 직접 실행합니다:

```sh
just --choose
just check
just doctor
just install          # 표준 XKB + fcitx5 (colemakp)
just install-kime     # 표준 XKB + kime (KDE Plasma / Hyprland)
just uninstall        # 관리 파일 제거 및 기존 설정 백업 복원
```

`$HOME`을 건드리지 않고 출력만 확인하려면:

```sh
uv run colemak-krl generate --out ./generated --variant colemakp --ime both
uv run colemak-krl verify
uv run colemak-krl install --ime both --config-home /tmp/test-cfg --state-home /tmp/test-state --dry-run
```

설치 시 `fcitx5`가 이미 실행 중이면 종료 시점에 `profile`을 덮어쓸 수 있으므로, `fcitx5-remote -e`로 먼저 종료하거나 `--stop-fcitx5` 옵션을 함께 사용하세요.

## 실앱 스모크 테스트 체크리스트

설치 후 터미널·에디터·브라우저에서 다음 항목을 확인합니다:

- [ ] `Right Alt` 한 번으로 메뉴바 포커스 없이 `영문(colemakp) ↔ 한글` 전환
- [ ] `살았다`, `좋아졌다`, `깎았다`, `닭이` 입력 시 `살아ㅆ다` 분리 없이 조합
- [ ] 영문·한글 모드 모두에서 `Ctrl+T`(물리 `KeyF`), `Alt+T` 정상 동작
- [ ] `Digit1` → `!`, `Shift+Digit1` → `1`, `BracketLeft` → `{`, `Shift+BracketLeft` → `[`, `Ctrl+Digit1` → `Ctrl+!`

## 검증 결과 (Proof)

Linux 환경에서 `uv`, `libxkbcommon`, `xkbcomp`로 헤드리스 검증한 결과입니다:

```text
Ran 15 tests in 1.357s — OK
OK colemakp            ctrl_preserve=False keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK colemak             ctrl_preserve=False keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK colemakp_caps_bksp  ctrl_preserve=False keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
OK colemak_caps_bksp   ctrl_preserve=False keys=47/47 colemak_shortcuts=17/17 swap_shortcuts=13/13 xkbcomp=ok
```
