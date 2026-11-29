import ctypes
import json
import os
import sys
import time

from PyQt6.QtCore import QPoint, Qt, QTimer
from PyQt6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QSystemTrayIcon,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

DEFAULT_INTERVAL = 1830  # 30분 30초
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_ABSOLUTE = 0x8000
MOUSEEVENTF_VIRTUALDESK = 0x4000

SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79


def enable_dpi_awareness() -> None:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


def get_cursor_pos() -> tuple[int, int]:
    pt = POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    return int(pt.x), int(pt.y)


def get_virtual_screen_rect() -> tuple[int, int, int, int]:
    vx = int(ctypes.windll.user32.GetSystemMetrics(SM_XVIRTUALSCREEN))
    vy = int(ctypes.windll.user32.GetSystemMetrics(SM_YVIRTUALSCREEN))
    vw = int(ctypes.windll.user32.GetSystemMetrics(SM_CXVIRTUALSCREEN))
    vh = int(ctypes.windll.user32.GetSystemMetrics(SM_CYVIRTUALSCREEN))
    if vw <= 0:
        vw = int(ctypes.windll.user32.GetSystemMetrics(0)) or 1920
    if vh <= 0:
        vh = int(ctypes.windll.user32.GetSystemMetrics(1)) or 1080
    return vx, vy, vw, vh


def move_cursor_virtual(x: int, y: int) -> None:
    ctypes.windll.user32.SetCursorPos(int(x), int(y))

    vx, vy, vw, vh = get_virtual_screen_rect()
    denom_x = max(1, vw - 1)
    denom_y = max(1, vh - 1)
    norm_x = int(round(((x - vx) / denom_x) * 65535))
    norm_y = int(round(((y - vy) / denom_y) * 65535))
    norm_x = max(0, min(65535, norm_x))
    norm_y = max(0, min(65535, norm_y))

    extra = ctypes.pointer(ctypes.c_ulong(0))
    ctypes.windll.user32.mouse_event(
        MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK,
        norm_x,
        norm_y,
        0,
        extra,
    )


def click_hardware(x: int, y: int, force_cursor: bool = True) -> None:
    extra = ctypes.pointer(ctypes.c_ulong(0))
    if force_cursor:
        move_cursor_virtual(x, y)
        time.sleep(0.08)
        move_cursor_virtual(x, y)
        time.sleep(0.05)
    else:
        move_cursor_virtual(x, y)
        time.sleep(0.05)

    ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, extra)
    time.sleep(0.08)
    ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, extra)


def create_tray_icon(color_hex: str = "#FBBF24") -> QIcon:
    pixmap = QPixmap(32, 32)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor(color_hex))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(3, 3, 26, 26)
    painter.setBrush(QColor("#0F131A"))
    painter.drawEllipse(11, 11, 10, 10)
    painter.end()
    return QIcon(pixmap)


def format_mmss(seconds: int) -> str:
    sec = max(0, int(seconds))
    mins = sec // 60
    rem = sec % 60
    return f"{mins:02d}:{rem:02d}"


def get_config_path() -> str:
    base_dir = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    target_dir = os.path.join(base_dir, "WuwaTappoClicker")
    os.makedirs(target_dir, exist_ok=True)
    return os.path.join(target_dir, "config.json")


class SingleInstanceGuard:
    def __init__(self, name: str = "Global\\WuwaTappoClickerSingleInstance"):
        self.mutex = ctypes.windll.kernel32.CreateMutexW(None, False, name)
        self.already_exists = False
        if self.mutex:
            ERROR_ALREADY_EXISTS = 183
            if ctypes.windll.kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
                self.already_exists = True

    def release(self) -> None:
        if self.mutex:
            ctypes.windll.kernel32.CloseHandle(self.mutex)
            self.mutex = None


DARK_QSS = """
QWidget#MainWin, QWidget#MiniWin {
    background-color: #161C26;
    color: #F1F5F9;
    font-family: "Segoe UI", "Malgun Gothic", sans-serif;
}
QFrame#TopBar {
    background-color: #1D2533;
    border-bottom: 1px solid #283244;
}
QFrame#Card, QFrame#Banner {
    background-color: #1D2533;
    border: 1px solid #283244;
    border-radius: 8px;
}
QLabel#Muted {
    color: #94A3B8;
    font-size: 11px;
}
QLabel#MetricTitle {
    color: #94A3B8;
    font-size: 11px;
}
QLabel#MetricValue {
    color: #F8FAFC;
    font-size: 14px;
    font-weight: 700;
}
QLabel#RemainValue {
    color: #38BDF8;
    font-size: 14px;
    font-weight: 700;
}
QLabel#MiniRemainValue {
    color: #38BDF8;
    font-size: 16px;
    font-weight: 700;
}
QLabel#CountValue {
    color: #34D399;
    font-size: 14px;
    font-weight: 700;
}
QSpinBox {
    background-color: #0F131A;
    color: #F1F5F9;
    border: 1px solid #283244;
    border-radius: 6px;
    padding: 4px 8px;
    font-size: 12px;
}
QPushButton {
    background-color: #0F131A;
    color: #E2E8F0;
    border: 1px solid #283244;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 12px;
}
QPushButton:hover {
    background-color: #243044;
}
QPushButton#BtnHelp {
    background-color: #1E293B;
    color: #E2E8F0;
    border: 1px solid #475569;
    font-size: 11px;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 10px;
}
QPushButton#BtnHelp:hover {
    background-color: #334155;
    color: #FFFFFF;
}
QPushButton#BtnMini {
    background-color: #082F49;
    color: #7DD3FC;
    border: 1px solid #0369A1;
    font-size: 11px;
    font-weight: 600;
    padding: 4px 8px;
}
QPushButton#BtnMini:hover {
    background-color: #0C4A6E;
}
QPushButton#BtnTrayTab {
    background-color: #1E293B;
    color: #E2E8F0;
    border: 1px solid #475569;
    font-size: 11px;
    font-weight: 600;
    padding: 4px 8px;
}
QPushButton#BtnTrayTab:hover {
    background-color: #334155;
    color: #FFFFFF;
}
QPushButton#BtnExit {
    background-color: #450A0A;
    color: #FECACA;
    border: 1px solid #991B1B;
    font-size: 11px;
    font-weight: 600;
    padding: 4px 8px;
}
QPushButton#BtnExit:hover {
    background-color: #7F1D1D;
}
QPushButton#BtnStart {
    background-color: #059669;
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    padding: 9px 12px;
    font-size: 12px;
    font-weight: 700;
}
QPushButton#BtnStart:hover {
    background-color: #10B981;
}
QPushButton#BtnPause {
    background-color: #D97706;
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    padding: 9px 12px;
    font-size: 12px;
    font-weight: 700;
}
QPushButton#BtnPause:hover {
    background-color: #F59E0B;
}
QCheckBox {
    color: #E2E8F0;
    font-size: 12px;
    spacing: 6px;
}
QTextEdit#LogBox {
    background-color: #0F131A;
    color: #CBD5E1;
    border: 1px solid #283244;
    border-radius: 8px;
    padding: 6px;
    font-family: "Consolas", "Malgun Gothic", monospace;
    font-size: 11px;
}
"""


class DraggableMixin:
    def init_drag(self) -> None:
        self._drag_pos: QPoint | None = None

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event) -> None:
        if self._drag_pos is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:
        self._drag_pos = None
        event.accept()


class MiniBarWindow(DraggableMixin, QWidget):
    def __init__(self, controller: "TappoClickerController"):
        super().__init__()
        self.init_drag()
        self.controller = controller
        self.setObjectName("MiniWin")
        self.setWindowTitle("타포 미니")
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
        )
        self.setStyleSheet(DARK_QSS)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 7, 10, 7)
        lay.setSpacing(6)

        self.dot = QLabel("●")
        self.dot.setStyleSheet("color: #FBBF24; font-size: 11px;")

        self.remain_lbl = QLabel(format_mmss(DEFAULT_INTERVAL))
        self.remain_lbl.setObjectName("MiniRemainValue")

        self.count_lbl = QLabel("0회")
        self.count_lbl.setObjectName("Muted")

        self.btn_toggle = QPushButton("시작")
        self.btn_toggle.setObjectName("BtnMini")
        self.btn_toggle.clicked.connect(self.controller.toggle_running)

        self.btn_expand = QPushButton("펼치기")
        self.btn_expand.setStyleSheet("padding: 4px 8px; font-size: 11px;")
        self.btn_expand.clicked.connect(lambda: self.controller.set_mini_mode(False))

        self.btn_tray = QPushButton("트레이 이동")
        self.btn_tray.setObjectName("BtnTrayTab")
        self.btn_tray.clicked.connect(self.controller.minimize_to_tray)

        self.btn_exit = QPushButton("완전 종료")
        self.btn_exit.setObjectName("BtnExit")
        self.btn_exit.clicked.connect(self.controller.exit_app)

        lay.addWidget(self.dot)
        lay.addWidget(self.remain_lbl)
        lay.addWidget(self.count_lbl)
        lay.addStretch()
        lay.addWidget(self.btn_toggle)
        lay.addWidget(self.btn_expand)
        lay.addWidget(self.btn_tray)
        lay.addWidget(self.btn_exit)

        self.resize(395, 42)


class MainClickerWindow(DraggableMixin, QWidget):
    def __init__(self, controller: "TappoClickerController"):
        super().__init__()
        self.init_drag()
        self.controller = controller
        self.setObjectName("MainWin")
        self.setWindowTitle("명조 타포 자동 클릭기")
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
        )
        self.setStyleSheet(DARK_QSS)

        full_layout = QVBoxLayout(self)
        full_layout.setContentsMargins(0, 0, 0, 0)
        full_layout.setSpacing(0)

        # 상단바: 상태 점 · 제목 · [?] · 미니 모드 · 트레이 이동 · 완전 종료
        top_bar = QFrame()
        top_bar.setObjectName("TopBar")
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(12, 8, 12, 8)
        top_layout.setSpacing(6)

        self.status_dot = QLabel("●")
        self.status_dot.setStyleSheet("color: #FBBF24; font-size: 11px;")
        title_lbl = QLabel("명조 타포 자동 클릭기")
        title_lbl.setStyleSheet("font-weight: 700; font-size: 13px;")

        self.btn_help = QPushButton("?")
        self.btn_help.setObjectName("BtnHelp")
        self.btn_help.setToolTip("사용 방법 보기")
        self.btn_help.clicked.connect(self.controller.show_help_popup)

        self.btn_mini = QPushButton("미니 모드")
        self.btn_mini.setObjectName("BtnMini")
        self.btn_mini.clicked.connect(lambda: self.controller.set_mini_mode(True))

        self.btn_tray_top = QPushButton("트레이 이동")
        self.btn_tray_top.setObjectName("BtnTrayTab")
        self.btn_tray_top.clicked.connect(self.controller.minimize_to_tray)

        self.btn_exit_top = QPushButton("완전 종료")
        self.btn_exit_top.setObjectName("BtnExit")
        self.btn_exit_top.clicked.connect(self.controller.exit_app)

        top_layout.addWidget(self.status_dot)
        top_layout.addWidget(title_lbl)
        top_layout.addWidget(self.btn_help)
        top_layout.addStretch()
        top_layout.addWidget(self.btn_mini)
        top_layout.addWidget(self.btn_tray_top)
        top_layout.addWidget(self.btn_exit_top)
        full_layout.addWidget(top_bar)

        body = QVBoxLayout()
        body.setContentsMargins(12, 10, 12, 12)
        body.setSpacing(10)

        banner = QFrame()
        banner.setObjectName("Banner")
        banner_layout = QHBoxLayout(banner)
        banner_layout.setContentsMargins(10, 7, 10, 7)

        self.lbl_state_badge = QLabel("대기 중")
        self.lbl_state_badge.setStyleSheet(
            "background-color: rgba(245, 158, 11, 0.16); color: #FCD34D;"
            "border: 1px solid rgba(245, 158, 11, 0.35); border-radius: 4px;"
            "padding: 2px 7px; font-size: 11px; font-weight: 700;"
        )
        banner_desc = QLabel("트레이 이동 시 백그라운드 유지 · 시작 즉시 1회 실행")
        banner_desc.setObjectName("Muted")
        dual_lbl = QLabel("멀티모니터 지원")
        dual_lbl.setObjectName("Muted")

        banner_layout.addWidget(self.lbl_state_badge)
        banner_layout.addWidget(banner_desc)
        banner_layout.addStretch()
        banner_layout.addWidget(dual_lbl)
        body.addWidget(banner)

        metrics_grid = QGridLayout()
        metrics_grid.setHorizontalSpacing(8)
        metrics_grid.setVerticalSpacing(8)

        self.val_first_start = QLabel("-")
        self.val_first_start.setObjectName("MetricValue")

        self.val_last_run = QLabel("-")
        self.val_last_run.setObjectName("MetricValue")

        self.val_remaining = QLabel(format_mmss(DEFAULT_INTERVAL))
        self.val_remaining.setObjectName("RemainValue")

        self.val_run_count = QLabel("0회")
        self.val_run_count.setObjectName("CountValue")

        cards_data = [
            ("최초 시작 시각", self.val_first_start),
            ("최근 진행 시각", self.val_last_run),
            ("다음 진행까지", self.val_remaining),
            ("실행 횟수", self.val_run_count),
        ]
        for idx, (label_txt, val_widget) in enumerate(cards_data):
            card = QFrame()
            card.setObjectName("Card")
            c_lay = QVBoxLayout(card)
            c_lay.setContentsMargins(10, 8, 10, 8)
            c_lay.setSpacing(2)
            t_lbl = QLabel(label_txt)
            t_lbl.setObjectName("MetricTitle")
            c_lay.addWidget(t_lbl)
            c_lay.addWidget(val_widget)
            metrics_grid.addWidget(card, 0, idx)

        body.addLayout(metrics_grid)

        cfg_card = QFrame()
        cfg_card.setObjectName("Card")
        cfg_lay = QVBoxLayout(cfg_card)
        cfg_lay.setContentsMargins(10, 9, 10, 9)
        cfg_lay.setSpacing(8)

        interval_row = QHBoxLayout()
        lbl_int = QLabel("반복 주기(초)")
        lbl_int.setStyleSheet("font-size: 12px; color: #E2E8F0;")
        self.spin_interval = QSpinBox()
        self.spin_interval.setRange(5, 86400)
        self.spin_interval.setValue(DEFAULT_INTERVAL)
        self.spin_interval.valueChanged.connect(self.controller.on_interval_changed)

        self.lbl_interval_hint = QLabel("30분 30초 (0.8s 간격 순차 클릭)")
        self.lbl_interval_hint.setObjectName("Muted")

        interval_row.addWidget(lbl_int)
        interval_row.addWidget(self.spin_interval)
        interval_row.addStretch()
        interval_row.addWidget(self.lbl_interval_hint)
        cfg_lay.addLayout(interval_row)

        coord_row = QHBoxLayout()
        coord_row.setSpacing(8)
        self.btn_box1 = QPushButton("윗상자 (3초): 미지정")
        self.btn_box2 = QPushButton("아래상자 (3초): 미지정")
        self.btn_box1.clicked.connect(lambda: self.controller.start_capture("box1"))
        self.btn_box2.clicked.connect(lambda: self.controller.start_capture("box2"))
        coord_row.addWidget(self.btn_box1)
        coord_row.addWidget(self.btn_box2)
        cfg_lay.addLayout(coord_row)

        opt_row = QHBoxLayout()
        self.chk_force_cursor = QCheckBox("독점 전체화면 강제 커서 이동")
        self.chk_force_cursor.setChecked(True)
        self.chk_force_cursor.stateChanged.connect(self.controller.save_config)

        self.chk_restore_cursor = QCheckBox("클릭 후 원래 위치 복구")
        self.chk_restore_cursor.setChecked(True)
        self.chk_restore_cursor.stateChanged.connect(self.controller.save_config)

        opt_row.addWidget(self.chk_force_cursor)
        opt_row.addStretch()
        opt_row.addWidget(self.chk_restore_cursor)
        cfg_lay.addLayout(opt_row)

        body.addWidget(cfg_card)

        self.btn_toggle = QPushButton("자동 클릭 시작 (즉시 1회 실행)")
        self.btn_toggle.setObjectName("BtnStart")
        self.btn_toggle.clicked.connect(self.controller.toggle_running)
        body.addWidget(self.btn_toggle)

        log_header = QHBoxLayout()
        lbl_log = QLabel("실행 로그")
        lbl_log.setObjectName("Muted")
        btn_clear = QPushButton("지우기")
        btn_clear.setStyleSheet("padding: 2px 7px; font-size: 11px;")
        btn_clear.clicked.connect(self.log_box_clear)
        log_header.addWidget(lbl_log)
        log_header.addStretch()
        log_header.addWidget(btn_clear)
        body.addLayout(log_header)

        self.log_box = QTextEdit()
        self.log_box.setObjectName("LogBox")
        self.log_box.setReadOnly(True)
        self.log_box.setFixedHeight(96)
        body.addWidget(self.log_box)

        full_layout.addLayout(body)
        self.resize(495, 445)

    def log_box_clear(self) -> None:
        self.log_box.clear()


class TappoClickerController:
    def __init__(self, app: QApplication):
        self.app = app
        self.box1: tuple[int, int] | None = None
        self.box2: tuple[int, int] | None = None
        self.is_running = False
        self.is_mini_mode = False
        self.is_hidden_to_tray = False
        self.run_count = 0
        self.first_start_str = "-"
        self.last_run_str = "-"
        self.next_deadline_mono: float | None = None
        self.paused_remaining_sec = DEFAULT_INTERVAL
        self.pending_capture: str | None = None
        self.notified_tray_once = False

        self.main_win = MainClickerWindow(self)
        self.mini_win = MiniBarWindow(self)

        self.load_config()
        self.init_tray()
        self.init_timers()
        self.refresh_all_ui()
        self.append_log("준비 완료. 궁금할 때는 상단 [?] 버튼을 눌러 사용법을 보세요.")

    def show_initial(self) -> None:
        self.main_win.show()

    def show_help_popup(self) -> None:
        help_text = (
            "1. 좌표 저장하기\n"
            "• [윗상자 (3초)]를 누른 뒤 3초 안에 게임에서 윗상자 위치에 마우스를 올려두세요.\n"
            "• 같은 방법으로 [아래상자 (3초)] 위치도 저장합니다. (한 번 저장하면 다음에도 기억됩니다.)\n\n"
            "2. 자동 클릭 시작하기\n"
            "• [자동 클릭 시작]을 누르면 즉시 1회 클릭하고, 설정한 주기(기본 1830초 = 30분 30초)마다 반복합니다.\n"
            "• 윗상자를 누른 뒤 0.8초 뒤 아래상자를 두 번 연속 클릭합니다.\n\n"
            "3. 화면·커서 옵션\n"
            "• 독점 전체화면 강제 커서 이동: 전체화면 게임에서도 마우스를 정확히 끌어와 클릭합니다.\n"
            "• 클릭 후 원래 위치 복구: 클릭이 끝나면 원래 있던 마우스 위치로 되돌려 줍니다.\n\n"
            "4. 창 숨기기 / 끄기\n"
            "• [미니 모드]: 남은 시간과 횟수만 작은 바 형태로 띄워 봅니다.\n"
            "• [트레이 이동]: 창만 숨기고 뒤에서 계속 동작합니다. (우측 하단 트레이 아이콘 더블클릭으로 다시 열기)\n"
            "• [완전 종료]: 프로그램을 완전히 끕니다."
        )
        QMessageBox.information(self.main_win, "사용 방법", help_text)

    def init_tray(self) -> None:
        self.tray = QSystemTrayIcon(self.main_win)
        self.tray.setIcon(create_tray_icon("#FBBF24"))
        self.tray.activated.connect(self.on_tray_activated)

        menu = QMenu()
        act_open = QAction("창 열기", self.main_win)
        act_open.triggered.connect(self.restore_from_tray)

        act_toggle = QAction("시작 / 일시정지", self.main_win)
        act_toggle.triggered.connect(self.toggle_running)

        act_exit = QAction("완전 종료", self.main_win)
        act_exit.triggered.connect(self.exit_app)

        menu.addAction(act_open)
        menu.addAction(act_toggle)
        menu.addSeparator()
        menu.addAction(act_exit)

        self.tray.setContextMenu(menu)
        self.tray.show()

    def init_timers(self) -> None:
        self.tick_timer = QTimer(self.main_win)
        self.tick_timer.setInterval(250)
        self.tick_timer.timeout.connect(self.on_tick)
        self.tick_timer.start()

        self.capture_timer = QTimer(self.main_win)
        self.capture_timer.setSingleShot(True)
        self.capture_timer.setInterval(3000)
        self.capture_timer.timeout.connect(self.finish_capture)

    def append_log(self, msg: str) -> None:
        ts = time.strftime("%H:%M:%S")
        self.main_win.log_box.append(f"[{ts}] {msg}")

    def load_config(self) -> None:
        path = get_config_path()
        if not os.path.exists(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            interval = int(data.get("interval", DEFAULT_INTERVAL))
            self.main_win.spin_interval.setValue(max(5, min(86400, interval)))
            self.paused_remaining_sec = self.main_win.spin_interval.value()

            b1 = data.get("box1")
            if isinstance(b1, list) and len(b1) == 2:
                self.box1 = (int(b1[0]), int(b1[1]))

            b2 = data.get("box2")
            if isinstance(b2, list) and len(b2) == 2:
                self.box2 = (int(b2[0]), int(b2[1]))

            self.main_win.chk_force_cursor.setChecked(bool(data.get("force_cursor", True)))
            self.main_win.chk_restore_cursor.setChecked(bool(data.get("restore_cursor", True)))
            self.append_log("저장된 설정과 좌표를 불러왔습니다.")
        except Exception as e:
            self.append_log(f"설정 불러오기 실패: {e}")

    def save_config(self) -> None:
        path = get_config_path()
        data = {
            "interval": int(self.main_win.spin_interval.value()),
            "box1": list(self.box1) if self.box1 else None,
            "box2": list(self.box2) if self.box2 else None,
            "force_cursor": bool(self.main_win.chk_force_cursor.isChecked()),
            "restore_cursor": bool(self.main_win.chk_restore_cursor.isChecked()),
        }
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            self.append_log(f"설정 저장 오류: {e}")

    def on_interval_changed(self, val: int) -> None:
        mins = val // 60
        rem = val % 60
        self.main_win.lbl_interval_hint.setText(f"{mins}분 {rem}초 (0.8s 간격 순차 클릭)")
        if not self.is_running:
            self.paused_remaining_sec = val
            self.refresh_all_ui()
        self.save_config()

    def start_capture(self, target: str) -> None:
        self.pending_capture = target
        label = "윗상자" if target == "box1" else "아래상자"
        self.append_log(f"3초 뒤 '{label}' 좌표를 저장합니다. 커서를 올려두세요.")
        self.capture_timer.start()

    def finish_capture(self) -> None:
        pos = get_cursor_pos()
        if self.pending_capture == "box1":
            self.box1 = pos
            self.append_log(f"윗상자 좌표 저장: X={pos[0]}, Y={pos[1]}")
        elif self.pending_capture == "box2":
            self.box2 = pos
            self.append_log(f"아래상자 좌표 저장: X={pos[0]}, Y={pos[1]}")
        self.pending_capture = None
        self.save_config()
        self.refresh_all_ui()

    def get_remaining_seconds(self) -> int:
        if not self.is_running or self.next_deadline_mono is None:
            return self.paused_remaining_sec
        return max(0, int(round(self.next_deadline_mono - time.monotonic())))

    def execute_click_cycle(self) -> None:
        if not self.box1 or not self.box2:
            self.append_log("좌표가 지정되지 않아 클릭을 건너뜁니다.")
            return

        orig_x, orig_y = get_cursor_pos()
        force_cursor = self.main_win.chk_force_cursor.isChecked()
        restore_cursor = self.main_win.chk_restore_cursor.isChecked()

        try:
            click_hardware(self.box1[0], self.box1[1], force_cursor=force_cursor)
            time.sleep(0.8)
            click_hardware(self.box2[0], self.box2[1], force_cursor=force_cursor)
            time.sleep(0.1)
            click_hardware(self.box2[0], self.box2[1], force_cursor=force_cursor)
        finally:
            if restore_cursor:
                time.sleep(0.08)
                move_cursor_virtual(orig_x, orig_y)

        self.run_count += 1
        self.last_run_str = time.strftime("%H:%M:%S")
        self.append_log(
            f"{self.run_count}회차 완료 (윗/아래 상자"
            + (", 커서 복구" if restore_cursor else "")
            + ")"
        )
        self.refresh_all_ui()

    def toggle_running(self) -> None:
        if not self.is_running:
            if not self.box1 or not self.box2:
                self.restore_from_tray()
                QMessageBox.information(
                    self.main_win,
                    "좌표 필요",
                    "먼저 윗상자와 아래상자 좌표를 각각 지정해 주세요.",
                )
                return

            now_str = time.strftime("%H:%M:%S")
            if self.first_start_str == "-":
                self.first_start_str = now_str

            self.is_running = True
            self.append_log("자동 클릭 시작 — 즉시 1회차 실행")
            self.execute_click_cycle()
            self.next_deadline_mono = time.monotonic() + int(self.main_win.spin_interval.value())
        else:
            self.paused_remaining_sec = self.get_remaining_seconds()
            self.is_running = False
            self.next_deadline_mono = None
            self.append_log("자동 클릭 일시정지")

        self.refresh_all_ui()

    def on_tick(self) -> None:
        if self.is_running and self.next_deadline_mono is not None:
            if time.monotonic() >= self.next_deadline_mono:
                self.execute_click_cycle()
                self.next_deadline_mono = time.monotonic() + int(self.main_win.spin_interval.value())
        self.refresh_all_ui()

    def refresh_all_ui(self) -> None:
        rem_str = format_mmss(self.get_remaining_seconds())
        mw = self.main_win
        mn = self.mini_win

        mw.btn_box1.setText(
            f"윗상자 (3초): ({self.box1[0]}, {self.box1[1]})" if self.box1 else "윗상자 (3초): 미지정"
        )
        mw.btn_box2.setText(
            f"아래상자 (3초): ({self.box2[0]}, {self.box2[1]})" if self.box2 else "아래상자 (3초): 미지정"
        )

        mw.val_first_start.setText(self.first_start_str)
        mw.val_last_run.setText(self.last_run_str)
        mw.val_remaining.setText(rem_str)
        mw.val_run_count.setText(f"{self.run_count}회")

        mn.remain_lbl.setText(rem_str)
        mn.count_lbl.setText(f"{self.run_count}회")

        if self.is_running:
            mw.lbl_state_badge.setText("실행 중")
            mw.lbl_state_badge.setStyleSheet(
                "background-color: rgba(16, 185, 129, 0.16); color: #6EE7B7;"
                "border: 1px solid rgba(16, 185, 129, 0.35); border-radius: 4px;"
                "padding: 2px 7px; font-size: 11px; font-weight: 700;"
            )
            mw.status_dot.setStyleSheet("color: #34D399; font-size: 11px;")
            mn.dot.setStyleSheet("color: #34D399; font-size: 11px;")

            mw.btn_toggle.setText("일시정지")
            mw.btn_toggle.setObjectName("BtnPause")
            mn.btn_toggle.setText("정지")
            self.tray.setIcon(create_tray_icon("#34D399"))
            state_txt = "실행 중"
        else:
            mw.lbl_state_badge.setText("대기 중")
            mw.lbl_state_badge.setStyleSheet(
                "background-color: rgba(245, 158, 11, 0.16); color: #FCD34D;"
                "border: 1px solid rgba(245, 158, 11, 0.35); border-radius: 4px;"
                "padding: 2px 7px; font-size: 11px; font-weight: 700;"
            )
            mw.status_dot.setStyleSheet("color: #FBBF24; font-size: 11px;")
            mn.dot.setStyleSheet("color: #FBBF24; font-size: 11px;")

            mw.btn_toggle.setText("자동 클릭 시작 (즉시 1회 실행)")
            mw.btn_toggle.setObjectName("BtnStart")
            mn.btn_toggle.setText("시작")
            self.tray.setIcon(create_tray_icon("#FBBF24"))
            state_txt = "대기 중"

        mw.btn_toggle.style().unpolish(mw.btn_toggle)
        mw.btn_toggle.style().polish(mw.btn_toggle)

        self.tray.setToolTip(
            f"명조 타포 자동 클릭기 [{state_txt}]\n"
            f"다음 진행: {rem_str} | 실행 횟수: {self.run_count}회"
        )

    def set_mini_mode(self, mini: bool) -> None:
        self.is_mini_mode = mini
        if self.is_hidden_to_tray:
            return

        if mini:
            self.main_win.hide()
            self.mini_win.show()
            self.mini_win.raise_()
        else:
            self.mini_win.hide()
            self.main_win.show()
            self.main_win.raise_()
            self.main_win.activateWindow()

    def minimize_to_tray(self) -> None:
        self.is_hidden_to_tray = True
        self.main_win.hide()
        self.mini_win.hide()
        if not self.notified_tray_once:
            self.notified_tray_once = True
            self.tray.showMessage(
                "명조 타포 자동 클릭기",
                "트레이로 이동했습니다. 백그라운드에서 계속 동작하며 [완전 종료]로 끌 수 있습니다.",
                QSystemTrayIcon.MessageIcon.Information,
                2500,
            )

    def restore_from_tray(self) -> None:
        self.is_hidden_to_tray = False
        self.set_mini_mode(self.is_mini_mode)

    def on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.restore_from_tray()

    def exit_app(self) -> None:
        self.is_running = False
        self.tick_timer.stop()
        self.capture_timer.stop()
        self.tray.hide()
        self.mini_win.hide()
        self.main_win.hide()
        self.app.quit()


def main() -> None:
    enable_dpi_awareness()
    guard = SingleInstanceGuard()
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    if guard.already_exists:
        QMessageBox.information(
            None,
            "이미 실행 중",
            "명조 타포 자동 클릭기가 이미 실행 중입니다.\n시스템 트레이 아이콘을 확인해 주세요.",
        )
        guard.release()
        sys.exit(0)

    try:
        controller = TappoClickerController(app)
        controller.show_initial()
        ret = app.exec()
    finally:
        guard.release()
    sys.exit(ret)


if __name__ == "__main__":
    main()