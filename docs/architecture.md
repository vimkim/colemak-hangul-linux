<p align="center"><strong>한국어</strong> · <a href="./architecture.en.md">English</a></p>

# colemak-hangul-linux 아키텍처, 대안 비교 및 한계

## 1. 개요

`colemak-hangul-linux`는 백그라운드에서 키 입력을 가로채는 **런타임 데몬이나 커널 드라이버가 아닙니다.**
[spec/colemakp.json](../spec/colemakp.json) v1.0.0 단일 명세(SSOT)를 바탕으로, Linux 표준 입력 파이프라인(사용자 XKB + `fcitx5` 또는 `kime`)이 읽을 설정 파일을 생성, 검증, 설치하는 **오프라인 설정 생성기 겸 XDG 설치기**입니다.

설치가 끝나고 나면 `colemak-hangul-linux` 프로세스는 전혀 떠 있지 않습니다. 실제 키 입력은 Linux의 XKB 레이어와 IME(`fcitx5` / `kime`)가 네이티브로 처리합니다.

---

## 2. 동작 원리 (Linux 입력 파이프라인)

Linux 데스크톱에서 키를 누르면 **하드웨어 키코드(evdev) -> XKB(키심 변환) -> IME(`fcitx5`/`kime`) -> 애플리케이션** 순서로 이벤트가 흐릅니다. `colemak-hangul-linux`는 이 중 **XKB 설정**과 **IME 설정** 두 계층을 조합해 세 가지 요구사항을 동시에 만족시킵니다.

1. 영문 모드에서는 `Colemak` 또는 `Colemakp` 배열로 입력하고, `Right Alt`를 누르면 메뉴 포커스 이동 없이 한영 전환(`Hangul`)만 수행한다.
2. 한글 모드에서는 **물리 QWERTY 위치 기준 KS X 5002 두벌식**으로 조합한다.
3. 한글 모드에서도 `Ctrl+T`나 `Alt+T` 같은 단축키는 **Colemak 위치(물리 `KeyF`) 기준**으로 동작한다.

```mermaid
flowchart LR
    HW["물리 키보드 (evdev 키코드)"] --> XKB["XKB (~/.config/xkb/symbols/colemak_hangul)"]
    XKB -->|"RALT / HNGL -> Hangul (수정자 비트 0)"| IME["IME (fcitx5 또는 kime)"]
    XKB -->|"비밀번호 창 / IME 비활성 (직접 입력)"| APP["애플리케이션"]
    IME -->|"영문 모드: XKB 출력 그대로 통과"| APP
    IME -->|"한글 모드 + 일반 문자: 물리 위치 기반 두벌식 조합"| APP
    IME -->|"한글 모드 + Ctrl/Alt 단축키: OS XKB(Colemak) 기준"| APP
```

### 2.1 XKB 레이어 ([`colemak_hangul_linux/xkb.py`](../colemak_hangul_linux/xkb.py))

- **`us(basic)` 기반 생성 (`us(colemak)` 미사용)**: 배포판 기본 `us(colemak)`은 `Right Alt`를 `AltGr(ISO_Level3_Shift)`로 할당합니다. `colemak-hangul-linux`는 `us(basic)`을 include한 뒤 47개 키를 명시적으로 덮어쓰며, `<RALT>`와 `<HNGL>`에 `type[Group1] = "ONE_LEVEL"`, `symbols[Group1] = [ Hangul ]`만 부여합니다. 수정자 비트(`Mod1`/`Mod5`)가 전혀 켜지지 않으므로 창 메뉴바가 열리지 않습니다.
- **4가지 변종 제공**: `colemakp`, `colemak`, `colemakp_caps_bksp`, `colemak_caps_bksp`를 하나의 `symbols/colemak_hangul`에 생성하고, 데스크톱 키보드 선택기가 인식하도록 `rules/evdev.xml`을 함께 씁니다.
- **`CapsLock -> BackSpace` 변종**: `<CAPS>`를 `type[Group1] = "TWO_LEVEL"`, `symbols[Group1] = [ BackSpace, Caps_Lock ]`, `actions[Group1] = [ NoAction(), LockMods(modifiers=Lock) ]`로 정의해 단독 입력은 `BackSpace`, `Shift+CapsLock`은 대소문자 잠금 토글로 동작하게 합니다.
- **옵트인 `--ctrl-preserve` (`COLEMAKP_SWAP`)**: `colemakp`는 숫자열(11키)과 `[`/`]`(2키) 등 13개 키(`colemakp_swap`)의 Base와 Shift를 맞바꿉니다. 표준 XKB(`TWO_LEVEL`)에서는 `Ctrl+Digit1`이 `Ctrl+!`로 나가지만, `--ctrl-preserve`를 주면 `types/colemak_hangul`에 `COLEMAKP_SWAP` 타입을 정의하고 `types/complete`를 확장해 `Control` 또는 `Mod1`이 눌렸을 때 Level1/Level2를 다시 뒤집어 `Ctrl+1`, `Ctrl+[`를 유지합니다(수정자 비트는 `preserve[...]`로 그대로 전달).

### 2.2 IME 레이어: 두벌식 물리 위치 + Colemak 단축키 공존

- **`fcitx5` ([`colemak_hangul_linux/fcitx5.py`](../colemak_hangul_linux/fcitx5.py))**:
  - `profile`에서 OS 기본 레이아웃(`Default Layout`)과 `Items/0`은 `colemak_hangul-<variant>`로 고정하고, `Items/1`(`hangul`)에는 `colemakp` 변형 시 `colemak_hangul-hangul_colemakp`(또는 `hangul_colemakp_caps_bksp`)를, 비-`p` `colemak` 변형 시 `us`를 지정합니다.
  - 덕분에 영문 입력과 `Ctrl+T`/`Alt+T` 같은 단축키는 OS XKB(Colemak) 기준을 유지하고, `fcitx5-hangul`의 자모 조합은 표준 두벌식 위치에 매핑되면서도 `colemakp` 변형에서는 13개 숫자/괄호 키(`` `1234567890 `` + `[ ]`)가 영문과 동일하게 Shift 반전됩니다.
  - `config`에서는 `[Hotkey/TriggerKeys]`를 `0=Hangul`로 두고 `[Hotkey/AltTriggerKeys]`를 비워 단독 `Shift` 오동작을 막으며, `conf/hangul.conf`에서는 `WordCommit=False`로 설정해 `살았다` 같은 쌍자음 입력 시 `살아ㅆ다`로 쪼개지는 문제를 방지합니다.
- **`kime` ([`colemak_hangul_linux/kime.py`](../colemak_hangul_linux/kime.py))**:
  - `engine.latin.preferred_direct: true`로 영문 입력을 XKB에 그대로 통과시킵니다.
  - 한글 모드에서는 XKB 심볼 대신 하드웨어 키코드를 직접 읽어 조합합니다(`word_commit: false`, `ComposeChoseongSsang`, `TreatJongseongAsChoseong` 활성화). `colemakp` 변형에서는 `layouts/dubeolsik_colemakp.yaml`을 생성해 `hangul.layout: dubeolsik_colemakp`로 13개 `colemakp_swap` 키의 Shift 반전을 맞추고, 비-`p` `colemak` 변형에서는 기본 `dubeolsik`을 사용합니다.

### 2.3 헤드리스 검증 및 안전한 XDG 설치 ([`verify.py`](../colemak_hangul_linux/verify.py), [`installer.py`](../colemak_hangul_linux/installer.py))

- **`verify.py`**: `ctypes`로 `libxkbcommon.so.0`을 직접 로드해 4개 변종 모두에 대해 47개 키(Base/Shift/CapsLock), 17개 `colemak` 단축키(`Ctrl`/`Alt`), 13개 `colemakp_swap` 키(`Ctrl`/`Alt`/`Ctrl+Shift`), `<RALT>` 수정자 누수(`eff == 0`), `<LALT>` `Mod1`, `CapsLock`/`Shift+CapsLock` 상태 머신과 `xkbcomp` 컴파일 성공 여부를 GUI 없이 검증합니다.
- **`installer.py`**: 모든 파일을 `$XDG_CONFIG_HOME`(`~/.config`) 아래에만 설치합니다. 기존 사용자 파일이 있으면 `$XDG_STATE_HOME/colemak-hangul-linux/backups/<timestamp>/`에 백업하고 `manifest.json`에 기록하므로 `uninstall` 시 원상 복구됩니다.

---

## 3. 왜 이 방식인가: 대안 대비 장단점 비교표

Linux에서 커스텀 영문 배열과 한글 두벌식을 함께 쓰는 주요 접근법 6가지를 비교하면 현재 설계를 택한 이유가 명확해집니다.

| 접근 방식 | 동작 계층 | 루트 권한 | Wayland / X11 | 두벌식 물리 위치 보존 | 한글 모드 Colemak 단축키 | 비밀번호 창 / TTY·로그인 화면 | 업데이트 내구성 | 핵심 장단점 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **현재 설계: 사용자 XDG XKB + IME (`fcitx5`/`kime`)** | 사용자 XKB + IME 설정 | 불필요 | 모두 지원 (단, DE/컴포지터별 활성화 필요) | 기본 보존 (`Layout=us` / 하드웨어 키코드) | 유지됨 | 비밀번호 창 유지 / TTY·로그인 화면 미적용 | 매우 높음 (`~/.config` 독립) | 표준 파이프라인을 써서 가볍고 안전함. 단, 홈로우 모드 등 Tap-Hold 불가, DE/IME 설정 파편화 영향 |
| **커널/evdev 리매퍼 (`keyd` / `kanata` / `interception-tools`)** | 커널 입력 장치(`uinput`) | 필요 (시스템 데몬) | 완전 무관 (TTY 포함) | **충돌** (영문 리매핑 시 두벌식 위치도 Colemak으로 뒤틀림) | 유지됨 | 모두 적용 | 높음 (별도 서비스) | TTY·로그인 화면까지 적용되고 Tap-Hold/레이어 자유도가 높음. 하지만 한글 IME 상태를 창별로 실시간 추적해 레이어를 자동 전환하기가 Wayland에서 극도로 까다로움 |
| **키보드 하드웨어 펌웨어 (`QMK` / `VIA` / `ZMK`)** | USB/BLE HID 펌웨어 | 불필요 | 완전 무관 | **충돌** (호스트가 받는 스캔코드 자체가 Colemak이라 두벌식 깨짐) | 유지됨 | 모두 적용 | 영구적 (키보드 내장) | OS 무관 이식성과 Tap-Hold 최고 수준. 단, 지원 키보드가 필요하고 호스트의 한영 상태와 키보드 레이어를 양방향 동기화하지 않으면 두벌식이 깨짐 |
| **IME 단독 영문+한글 구현 (`fcitx5` / `kime` 내부)** | IME 엔진 내부 | 불필요 | IME 프로토콜 의존 | 보존 가능 | IME 구현 의존 | **비밀번호 창에서 QWERTY로 풀림** / TTY 미적용 | 높음 | `fcitx5`는 영문을 XKB에 의존하고 `kime`은 `colemakp` 내장 레이아웃이 없음. IME가 꺼지는 비밀번호 입력창·일부 게임에서 배열이 풀리는 치명적 약점 |
| **시스템 XKB 직접 수정 (`/usr/share/X11/xkb/`)** | 시스템 XKB DB | 필요 (`sudo`) | 모두 지원 | 보존 (IME 조합 시) | 유지됨 | 로그인 화면에도 적용 가능 / TTY 미적용 | **취약** (`xkeyboard-config` 업데이트 시 덮어씌워짐) | 시스템 전역 적용은 되지만 패키지 업그레이드 때마다 패치가 유실되거나 충돌 위험이 있음 |
| **`xmodmap` 리매핑** | X11 클라이언트 프로토콜 | 불필요 | **X11 전용 (Wayland 불가)** | X11에서도 IME와 충돌 빈번 | 불안정 | 장치 재연결/레이아웃 전환 시 초기화 | 낮음 (레거시) | 현대 Wayland 데스크톱에서 동작하지 않으며 X11에서도 유지보수 수명이 끝난 방식 |

### 대안을 고려할 만한 경우

- **TTY 가상 콘솔이나 로그인 화면(SDDM/GDM)에서도 Colemak을 써야 한다면**: 영문 전용 환경이거나 한영 전환 동기화를 직접 스크립트로 엮을 의향이 있다면 `keyd` / `kanata`가 적합합니다.
- **Tap-Hold(예: 스페이스 길게 눌러 레이어, 홈로우 모드)가 꼭 필요하다면**: `QMK` 또는 `kanata`가 필요하지만, 한글 입력 중 키보드 레이어와 IME 상태 동기화 문제를 별도로 해결해야 합니다.
- **한글을 전혀 쓰지 않거나 세벌식·다국어(`AltGr`)가 주력이라면**: 표준 `us(colemak)` 또는 각 IME의 전용 레이아웃을 쓰는 편이 단순합니다.

---

## 4. 자세한 한계 및 트레이드오프

### 4.1 `--ctrl-preserve`의 `types/complete` 오버라이드 및 앱별 편차

- **기본값(`ctrl_preserve=False`)**: XKB의 표준 `TWO_LEVEL`을 유지합니다. 따라서 `Digit1`은 `!`/`1`, `BracketLeft`는 `{`/`[`가 되고, `Ctrl+Digit1`은 `Ctrl+!`, `Ctrl+BracketLeft`는 `Ctrl+{`로 전달됩니다(Windows 자매 프로젝트 `colemak-hangul-win`의 `Ctrl+1`/`Ctrl+[` 유지 동작과 다릅니다).
- **옵트인(`--ctrl-preserve`)의 구조적 부작용**:
  - `~/.config/xkb/types/complete`를 새로 만들어 시스템 `types/complete`를 가립니다([`xkb.py`](../colemak_hangul_linux/xkb.py#L242-L256)). XKB 문법상 동명 파일 재귀 `include`를 피하려고 `basic`, `mousekeys`, `pc`, `iso9995`, `level5`, `extra`, `numpad`, `colemak_hangul`을 정적으로 나열하므로, 향후 배포판 `xkeyboard-config`가 `types/complete`에 새 타입을 추가하면 누락될 수 있습니다.
  - 일부 게임, 원격 데스크톱/VM, 또는 XKB 키심 대신 물리 키코드(`event.code`)를 직접 바인딩하는 앱/브라우저 단축키는 `COLEMAKP_SWAP` 타입을 무시하고 물리 키 기준으로 동작할 수 있습니다.

### 4.2 데스크톱 환경·IME·앱 파편화와 비-GUI 세션 미적용

- **자동 활성화 없음**: `colemak-hangul-linux install`은 설정 파일을 XDG 경로에 배치할 뿐, 데스크톱 환경의 활성 입력기/레이아웃 설정을 직접 바꾸지 않습니다. KDE Plasma(시스템 설정 -> 가상 키보드), GNOME 설정, Hyprland(`hyprland.conf`), X11(`setxkbmap -I"$HOME/.config/xkb"`)에서 사용자가 직접 선택해야 합니다.
- **GNOME Wayland에서 `kime-wayland` 불가**: GNOME Mutter는 `zwp_input_method_v2` 프로토콜을 지원하지 않으므로 GNOME Wayland에서는 `kime` 대신 `fcitx5`를 사용해야 합니다([`doctor.py`](../colemak_hangul_linux/doctor.py#L101-L104)).
- **`fcitx5` 구버전(`< 5.1.12`) `Alt+키` 버그**: 구버전 `fcitx5`에서는 `customXkbState` 처리 문제로 한글 모드에서 `Alt+키` 단축키가 제대로 전달되지 않는 이슈(`fcitx5-hangul#19`)가 있습니다([`doctor.py`](../colemak_hangul_linux/doctor.py#L94-L99)).
- **Chromium/Electron 앱 플래그**: Wayland 환경의 Chromium/Electron 앱은 `--enable-wayland-ime` 플래그가 없으면 IME가 붙지 않거나 한글 조합/단축키가 어긋날 수 있습니다.
- **로그인 화면(SDDM/GDM) 및 TTY 콘솔 미적용**: `~/.config/xkb`는 사용자 그래픽 세션 로그인 이후에만 로드되므로, 디스플레이 매니저 로그인 프롬프트나 `Ctrl+Alt+F3` 리눅스 TTY 콘솔에서는 QWERTY가 유지됩니다.

### 4.3 IME 설정 파일 비병합(전체 덮어쓰기) 및 실행 중 `fcitx5` 충돌

- **템플릿 전체 덮어쓰기**: [`fcitx5.py`](../colemak_hangul_linux/fcitx5.py)와 [`kime.py`](../colemak_hangul_linux/kime.py)는 기존 `fcitx5/profile`, `fcitx5/config`, `fcitx5/conf/hangul.conf`, `kime/config.yaml`을 파싱해 병합하지 않고 완성된 템플릿으로 덮어씁니다.
  - 기존 파일은 `manifest.json`과 함께 백업되므로 `uninstall`로 복구할 수는 있지만, 일본어(Mozc)·중국어 입력기나 개인 단축키·애드온 설정이 이미 있었다면 설치 후 수동으로 다시 합쳐야 합니다.
- **실행 중인 `fcitx5`의 `profile` 되돌리기**: `fcitx5`는 종료 시 메모리에 있던 `profile`을 디스크에 다시 씁니다. `fcitx5`가 켜진 상태에서 `install`하면 재시작·종료 순간 새 `profile`이 덮어씌워져 날아갈 수 있으므로, 반드시 `fcitx5-remote -e`로 먼저 종료하거나 `--stop-fcitx5` 옵션을 사용해야 합니다([`installer.py`](../colemak_hangul_linux/installer.py#L217-L233)).

### 4.4 고정된 레이아웃·입력 범위 제약

- **ANSI-104 47키 전단사 강제**: [`spec.py`](../colemak_hangul_linux/spec.py)가 47개 물리 키와 출력 가능한 ASCII 94자(`0x21..0x7E`)의 일대일 전단사 및 `altgr = null`을 엄격히 검증합니다. 따라서 ISO-105 키보드의 추가 키(`<LSGT>`), 세벌식 자판, `AltGr`/데드키(dead key)를 쓰는 유럽어 악센트 입력은 범위 밖입니다.
- **QWERTY 위치 단축키(`shortcut_mapping: "qwerty"`) 미구현**: `spec/colemakp.json`의 `extensions.shortcut_mapping`에는 `["colemak", "qwerty"]` 선택지가 정의되어 있으나, 현재 `colemak-hangul-linux`에는 Colemak 위치 기준 단축키만 구현되어 있고 QWERTY 위치 단축키 모드는 구현되어 있지 않습니다.

### 4.5 자동 검증의 경계 (XKB 레이어 vs 실제 한글 조합 E2E)

- `just check`와 `colemak-hangul-linux verify`는 `libxkbcommon` + `xkbcomp` 수준에서 키심, 수정자 소비 여부, `Right Alt` 수정자 누수, `CapsLock` 상태 전이까지만 헤드리스로 100% 검증합니다.
- 실제 `fcitx5-hangul` / `kime` 엔진이 GTK, Qt, Electron, 터미널 등 각 툴킷에서 `살았다` 같은 쌍자음 입력을 깨뜨리지 않는지, 한글 모드 중 단축키가 모든 앱에서 잘 먹는지는 자동 E2E 테스트가 없으므로 `README`의 스모크 체크리스트를 통한 수동 확인이 필요합니다.

### 4.6 하드웨어/커널 리매퍼와의 이중 매핑 충돌

- `colemak-hangul-linux`는 키보드가 **표준 ANSI QWERTY 스캔코드**를 보낸다고 가정합니다. 키보드 펌웨어(QMK/VIA/ZMK)나 `keyd`/`kanata`가 이미 키 입력을 Colemak으로 변환해 올리고 있다면 영문은 이중 매핑되고 한글 두벌식은 Colemak 위치로 뒤섞입니다.

---

## 5. 코드 구성 참고

| 파일 | 역할 |
| --- | --- |
| [`spec/colemakp.json`](../spec/colemakp.json) | 47키 ANSI-104 단일 명세 (SSOT v1.0.0) |
| [`colemak_hangul_linux/spec.py`](../colemak_hangul_linux/spec.py) | 명세 로더 및 94자 아스키 전단사 검증기 |
| [`colemak_hangul_linux/xkb.py`](../colemak_hangul_linux/xkb.py) | 4개 변종 `symbols/colemak_hangul`, `rules/evdev.xml`, 옵트인 `types/colemak_hangul`·`types/complete` 생성 |
| [`colemak_hangul_linux/fcitx5.py`](../colemak_hangul_linux/fcitx5.py) | `fcitx5` `profile`, `config`, `conf/hangul.conf` 생성 |
| [`colemak_hangul_linux/kime.py`](../colemak_hangul_linux/kime.py) | `kime` `config.yaml` 및 `layouts/dubeolsik_colemakp.yaml` 생성 |
| [`colemak_hangul_linux/verify.py`](../colemak_hangul_linux/verify.py) | `libxkbcommon` + `xkbcomp` 헤드리스 검증기 |
| [`colemak_hangul_linux/doctor.py`](../colemak_hangul_linux/doctor.py) | 세션/DE/IME 버전/환경변수/분리 버그 설정 진단기 |
| [`colemak_hangul_linux/installer.py`](../colemak_hangul_linux/installer.py) | `manifest.json` 백업·롤백을 지원하는 XDG 설치/제거기 |
| [`colemak_hangul_linux/cli.py`](../colemak_hangul_linux/cli.py) | CLI 진입점 (`keymap`, `generate`, `verify`, `install`, `uninstall`, `doctor`) |
