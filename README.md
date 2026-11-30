# 명조 타포 자동 클릭기 (Wuthering Waves Tappo Auto Clicker)

《명조: 워더링 웨이브》 타포 콘텐츠를 설정한 주기(기본 `1830`초 = `30분 30초`)마다 자동 클릭하는 `PyQt6` 기반 Windows 트레이 유틸리티입니다.

> **⚠️ 필수 안내 — 관리자 권한 실행**  
> 클릭이 정상적으로 동작하려면 **반드시 관리자 권한으로 실행**해야 합니다. `wuwa_tappo_clicker.exe` 파일 **우클릭 → 속성 → 호환성 → 관리자 권한으로 이 프로그램 실행**에 체크한 뒤 실행해 주세요.

## ✨ 주요 기능
- **시작 즉시 1회 실행 및 주기 반복**: 시작 버튼을 누르면 대기 없이 즉시 1회차를 실행하고, 이후 설정한 주기(`time.monotonic()` 기준)마다 반복합니다.
- **순차 클릭 흐름**: 윗상자 클릭 → `0.8초` 대기 → 아래상자 2회 연속 클릭(`0.1초` 간격)으로 동작합니다.
- **독점 전체화면 강제 커서 이동 & 원래 위치 복구**: 클릭 직전 커서 좌표를 백업한 뒤 `SetCursorPos` 및 절대좌표 `mouse_event`로 이동·클릭하고, 옵션에 따라 원래 좌표로 되돌립니다.
- **멀티모니터 가상 화면 좌표 지원**: `SM_XVIRTUALSCREEN` 등 전체 가상 화면 영역을 기준으로 좌표를 계산해 더블 모니터 환경에서도 클릭 위치를 맞춥니다.
- **알탭 제외 트레이 상주 & 미니 모드**: `Alt + Tab` 목록에서 빠진 트레이 상주 구조이며, 한 줄 **미니 모드**, **트레이 이동**, **완전 종료**, 상단 **`?`** 사용법 안내 팝업을 제공합니다.
- **설정 자동 저장 & 중복 실행 방지**: 주기, 윗/아래 상자 좌표, 옵션이 `%LOCALAPPDATA%\WuwaTappoClicker\config.json`에 저장되며 중복 실행을 차단합니다.

## 🛠️ 빌드 및 사용 방법
1. 단일 실행 파일(`.exe`) 빌드:
   ```bash
   python -m PyInstaller --onefile --noconsole wuwa_tappo_clicker.py
   ```
2. 생성된 `dist\wuwa_tappo_clicker.exe` **우클릭 → 속성 → 호환성 → 관리자 권한으로 이 프로그램 실행** 체크
3. 실행 후 상단 **`?`** 버튼을 눌러 사용 방법 확인 및 좌표 지정 후 시작

---

## Wuthering Waves Tappo Auto Clicker

A Windows system-tray utility built with `PyQt6` that automates clicking for *Wuthering Waves* Tappo content on a configurable interval (default `1830`s = `30m 30s`).

> **⚠️ Required — Run as Administrator**  
> **Running as administrator is required** for clicking to work properly. Right-click `wuwa_tappo_clicker.exe` → **Properties** → **Compatibility** → check **Run this program as an administrator** before launching.

## ✨ Key Features
- **Immediate First Run & Interval Loop**: Executes the first click cycle immediately upon clicking Start, then repeats on the configured interval (`time.monotonic()`-based).
- **Sequential Click Pattern**: Clicks the top box, waits `0.8`s, and double-clicks the bottom box (`0.1`s apart).
- **Exclusive Fullscreen Forced Cursor Move & Position Restore**: Saves the cursor position right before clicking, moves and clicks using `SetCursorPos` and absolute `mouse_event`, and optionally restores the cursor to its original spot.
- **Multi-Monitor Virtual Screen Coordinate Support**: Normalizes coordinates across the entire virtual desktop (`SM_XVIRTUALSCREEN`, etc.) for accurate clicking on dual-monitor setups.
- **Tray Residency (Excluded from Alt+Tab) & Mini Mode**: Stays in the system tray outside `Alt + Tab`, featuring a compact single-line **Mini Mode**, **Move to Tray**, **Exit**, and a **`?`** quick-guide popup.
- **Auto-Saved Settings & Single Instance Guard**: Persists interval, box coordinates, and options to `%LOCALAPPDATA%\WuwaTappoClicker\config.json` and prevents duplicate launches via a mutex.

## 🛠️ Build & Usage
1. Build standalone executable:
   ```bash
   python -m PyInstaller --onefile --noconsole wuwa_tappo_clicker.py
   ```
2. Right-click `dist\wuwa_tappo_clicker.exe` → **Properties** → **Compatibility** → check **Run this program as an administrator**.
3. Launch the app, click **`?`** in the top bar for a quick guide, capture coordinates, and start.
