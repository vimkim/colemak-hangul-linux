# Right Alt(한/영) 전환 및 IME 트러블슈팅 (Linux)

`colemak-hangul-linux` 설치 후 영문(`Colemak` / `Colemakp`) 입력은 되는데 `Right Alt` / `한/영` 키로 한영 전환이 되지 않거나 창 메뉴바가 열릴 때, 또는 한글 조합·기호 반전이 기대와 다를 때의 진단 순서와 해결 방법입니다.

- 아키텍처 개요: [`docs/architecture.md`](./architecture.md)
- Windows 자매 가이드: [vimkim/colemak-hangul-win `docs/troubleshooting-right-alt.md`](https://github.com/vimkim/colemak-hangul-win/blob/main/docs/troubleshooting-right-alt.md)

## 1. 증상

- `colemak_hangul` 레이아웃에서 영문 입력은 정상 동작하지만 `Right Alt`를 눌러도 한영 전환이 되지 않음.
- `Right Alt`를 누를 때마다 창 메뉴바가 열리거나 `AltGr` 특수문자가 입력됨.
- 영문 `Colemakp`는 `! @ # { }`가 나오는데 한글 모드에서는 `1 2 3 [ ]`로 나오거나, `살았다` 입력 시 `살아ㅆ다`로 쪼개짐.
- KDE Plasma Wayland에서 설정 파일을 바꿨는데도 이전 키보드 레이아웃이나 예전 IME 설정이 계속 유지됨.

## 2. 한 번에 상태 점검

터미널에서 아래 명령을 실행하면 세션 종류, XKB 검증 결과, KDE 설정, `kime` / `fcitx5` 상태를 한 번에 확인할 수 있습니다.

```sh
uv run colemak-hangul-linux doctor

echo "=== ~/.config/xkb ==="
ls -la ~/.config/xkb/symbols ~/.config/xkb/rules ~/.config/xkb/types 2>/dev/null

echo "=== KDE kxkbrc / live Layouts ==="
kreadconfig6 --file kxkbrc --group Layout --key LayoutList 2>/dev/null
kreadconfig6 --file kxkbrc --group Layout --key VariantList 2>/dev/null
busctl --user call org.kde.keyboard /Layouts org.kde.KeyboardLayouts getLayoutsList 2>/dev/null

echo "=== kime / fcitx5 ==="
command -v kime-check >/dev/null && kime-check || true
command -v fcitx5-diagnose >/dev/null && fcitx5-diagnose | head -n 40 || true
```

정상 기준값:

- `colemak-hangul-linux doctor`: `Installed XKB: ok (ctrl_preserve=False)` (또는 `True`), `warnings` 없음.
- `~/.config/xkb/symbols/` 아래에 기존 워크어라운드 파일(`us`, `colemakp` 등) 없이 `colemak_hangul`이 존재.
- KDE Plasma 사용 시 `LayoutList=colemak_hangul`, `VariantList=colemakp`(또는 선택한 변종), `getLayoutsList`에 `"colemak_hangul"` 반영.
- `kime` 사용 시 `kime-check`가 `Ok Config file`, `Ok Engine works`, `Ok Plasma virtual keyboard has kime` 출력.

## 3. 실시간 키 이벤트 확인

실제 XKB / Wayland / X11 / 커널 계층에서 `Right Alt`와 `한/영` 키가 어떤 키심(keysym)과 수정자(modifier)로 들어오는지 확인합니다.

```sh
# Wayland (xkbcommon-utils)
xkbcli interactive-wayland

# raw evdev + XKB (현재 ~/.config/xkb 규칙 기준으로 확인)
xkbcli interactive-evdev --include "$HOME/.config/xkb" --include-defaults --layout colemak_hangul --variant colemakp

# Wayland 프로토콜 이벤트 창 확인 (wev 설치 시)
wev

# X11 / XWayland
xev -event keyboard
```

### 캡처 결과 판별표

| 관측된 키심 / 상태 | 의미 | 해석 / 조치 |
| --- | --- | --- |
| `keysym: Hangul`, `modifiers: 0` (또는 `[]`) | 정상 | `<RALT>` / `<HNGL>`이 수정자 비트 없이 `Hangul`만 내보냄. IME 핫키 확인 |
| `ISO_Level3_Shift` 또는 `Alt_R` + `Mod5` | `us(colemak)` 등 AltGr 포함 레이아웃 잔존 | 원인 1 참고 (`~/.config/xkb/symbols/us`·`colemakp` 제거 및 레이아웃 재선택) |
| `Alt_R` + `Mod1` (창 메뉴바 열림) | 표준 `us(basic)`의 `<RALT>` 미치환 | `colemak_hangul` 레이아웃이 실제로 활성화되지 않음 (원인 2 참고) |
| 전용 한/영 키 (`keycode 130` / `KEY_HANGEUL`) | `<HNGL>` 경로 입력 | `colemak_hangul`에서 `<HNGL>`도 `Hangul`로 매핑됨. IME에서 `Hangul` 트리거 확인 |
| `Ctrl+RAlt`처럼 `Mod1` 동반 (`M-AltR`) | `Alt` 상태가 남아 조합됨 | `kime`은 `AltR`과 `M-AltR` 모두 토글 바인딩; `fcitx5`는 `Hangul` 키심 전환 확인 |

## 4. 원인별 해결 방법

### 원인 1: 기존 `~/.config/xkb/symbols/us` 또는 `colemakp` 워크어라운드가 남아 있음

- **증상**: 예전에 수동으로 만든 `~/.config/xkb/symbols/us`나 `colemakp`가 시스템 `us(colemak)`(`AltGr` 포함)을 포함하거나, KDE `kxkbrc`가 여전히 옛 `colemakp` 레이아웃을 가리키고 있습니다.
- **해결**:
  1. 기존 `~/.config/xkb/symbols/us` 또는 `~/.config/xkb/symbols/colemakp`를 제거(또는 백업 이동)합니다.
  2. `colemak-hangul-linux install`을 다시 실행해 `colemak_hangul`을 설치하고, 데스크톱 레이아웃을 `colemak_hangul`(`colemakp`)로 바꿉니다.

### 원인 2: KDE Plasma 6 Wayland에서 `kxkbrc` / 가상 키보드 설정 미반영

- **증상**: `install`을 마쳤는데도 `busctl --user call org.kde.keyboard /Layouts org.kde.KeyboardLayouts getLayoutsList`에 예전 레이아웃이 보이거나, `kime` / `fcitx5`가 이전 설정으로 계속 동작합니다.
- **해결**:
  1. KDE Plasma 6에서 `kxkbrc`를 갱신하면서 `--notify`로 KWin `KConfigWatcher`에 변경을 알립니다.
     ```sh
     kwriteconfig6 --notify --file kxkbrc --group Layout --key LayoutList colemak_hangul
     kwriteconfig6 --notify --file kxkbrc --group Layout --key VariantList colemakp
     ```
     (`kwriteconfig6 --notify`는 값이 실제로 바뀔 때만 `ConfigChanged` 알림을 보냅니다. 이미 같은 값이 파일에 들어 있었다면 잠시 `us`로 바꿨다가 다시 `colemak_hangul`로 되돌리거나 로그아웃 후 재로그인하세요. KWin 전체 설정 재적용 명령 문법은 `busctl --user call org.kde.KWin /KWin org.kde.KWin reconfigure`입니다.)
  2. `kime`이나 `fcitx5`는 KWin Wayland의 가상 키보드 설정(`시스템 설정 -> 키보드 -> 가상 키보드`)으로 실행되므로, 가상 키보드를 껐다 다시 선택하거나 **로그아웃 후 재로그인**해야 새 XKB 키맵과 IME 설정이 모든 앱에 일관되게 적용됩니다.
  3. 터미널에서 `kime`을 직접 수동 실행하면 KWin의 `WAYLAND_SOCKET`이 연결되지 않아 Wayland 앱에 붙지 않으므로, 반드시 KWin 가상 키보드 설정으로 실행되도록 둡니다.

### 원인 3: `kime`에서 `AltR` / `M-AltR` / `dubeolsik_colemakp` 미적용

- **증상**: `kime-check`에서 `User config does not exists will use default config`가 나오거나, `colemakp` 한글 모드에서 숫자열·`[ ]` 키 반전이 적용되지 않습니다.
- **해결**:
  1. `uv run colemak-hangul-linux install --variant colemakp --ime kime`을 실행해 `~/.config/kime/config.yaml`과 `~/.config/kime/layouts/dubeolsik_colemakp.yaml`을 생성합니다.
  2. `config.yaml`의 `engine.global_hotkeys`에 `AltR`, `M-AltR`, `Hangul`이 모두 `!Toggle [Hangul, Latin]` / `result: Consume`으로 들어 있는지 확인합니다.
  3. `kime-check`로 설정 문법과 KWin 가상 키보드 연결(`Ok Plasma virtual keyboard has kime`)을 확인합니다.

### 원인 4: `fcitx5` 실행 중 덮어쓰기, `Shift` 트리거, `WordCommit`, 구버전 `Alt` 버그

- **증상**: `install` 직후에는 됐는데 재부팅/종료 후 `profile`이 원래대로 돌아가거나, `살았다`가 `살아ㅆ다`로 쪼개지거나, 한글 모드에서 `Alt+T`가 동작하지 않습니다.
- **해결**:
  1. `fcitx5`가 실행 중일 때는 `fcitx5-remote -e`로 먼저 종료하거나 `--stop-fcitx5`를 붙여 설치한 뒤 `fcitx5 -d`로 다시 시작합니다.
  2. `uv run colemak-hangul-linux doctor`를 실행해 `[Hotkey/AltTriggerKeys]`의 `Shift` 잔존 여부, `WordCommit=True` 여부, `fcitx5 < 5.1.12`(`fcitx5-hangul#19`) 경고를 확인합니다.

### 원인 5: Chromium / Electron 앱 또는 GNOME Wayland 호환성

- **증상**: 터미널이나 GTK/Qt 기본 앱에서는 되는데 Chrome, VS Code, Electron 앱에서 IME가 붙지 않거나, GNOME Wayland에서 `kime`이 전혀 동작하지 않습니다.
- **해결**:
  - **Chromium / Electron (Wayland)**: `--enable-wayland-ime` 플래그(예: Chrome flags 또는 `~/.config/electron-flags.conf`)를 추가합니다.
  - **GNOME Wayland**: Mutter가 `zwp_input_method_v2`를 지원하지 않으므로 `kime` 대신 `fcitx5`(`just install`)를 사용합니다.

## 5. 변경 사항별 반영 시점

| 변경 항목 | 필요한 작업 |
| --- | --- |
| `~/.config/xkb/*` + `kxkbrc` | `kwriteconfig6 --notify` (이미 열린 앱이 예전 키맵을 캐시하면 앱 재시작 또는 **재로그인 1회**) |
| `~/.config/kime/config.yaml` / `layouts/*.yaml` | 가상 키보드(`kime`) 재시작 또는 **재로그인 1회** |
| `~/.config/fcitx5/*` | 설치 전 `fcitx5-remote -e` 종료 후 `fcitx5 -d` 재시작 |
| `~/.config/environment.d/*.conf` (`GTK_IM_MODULE` 등) | **로그아웃 후 재로그인 1회** |
