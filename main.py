"""Skypost — A cute Bluesky desktop posting app."""

import random
import sys

from atproto import Client
from PyQt6.QtCore import (
    Qt,
    QThread,
    pyqtSignal,
    QTimer,
)
from PyQt6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QLinearGradient,
    QPainter,
    QPen,
    QPixmap,
)
from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

# ---------------------------------------------------------------------------
# Color Palette
# ---------------------------------------------------------------------------
GRADIENT_TOP = "#1B1464"
GRADIENT_MID = "#4B0082"
GRADIENT_BOTTOM = "#FF6B8A"
STAR_YELLOW = "#FFE566"
STAR_WHITE = "#FFFFFF"
INPUT_BG = "rgba(42, 27, 107, 200)"
INPUT_BORDER = "#7B68EE"
INPUT_BORDER_FOCUS = "#FFE566"
INPUT_TEXT = "#F0E6FF"
PLACEHOLDER_COLOR = "#8B7EC8"
BTN_PRIMARY_BG = "#FFE566"
BTN_PRIMARY_TEXT = "#1B1464"
BTN_LOGOUT_BG = "#FF6B8A"
SUCCESS_COLOR = "#90EE90"
ERROR_COLOR = "#FFB6C1"

MAX_CHARS = 300
WARN_CHARS = 280

# ---------------------------------------------------------------------------
# Stylesheet
# ---------------------------------------------------------------------------
STYLESHEET = """
QLineEdit, QTextEdit {
    background: %(input_bg)s;
    border: 2px solid %(input_border)s;
    border-radius: 12px;
    color: %(input_text)s;
    padding: 8px 12px;
    font-size: 13px;
}
QLineEdit:focus, QTextEdit:focus {
    border: 2px solid %(input_border_focus)s;
}
QPushButton#primaryBtn {
    background: %(btn_primary_bg)s;
    color: %(btn_primary_text)s;
    border: none;
    border-radius: 12px;
    padding: 10px 28px;
    font-size: 14px;
    font-weight: bold;
}
QPushButton#primaryBtn:hover {
    background: #FFD700;
}
QPushButton#primaryBtn:disabled {
    background: rgba(255, 229, 102, 80);
    color: rgba(27, 20, 100, 100);
}
QPushButton#logoutBtn {
    background: %(btn_logout_bg)s;
    color: white;
    border: none;
    border-radius: 8px;
    padding: 5px 14px;
    font-size: 12px;
    font-weight: bold;
}
QPushButton#logoutBtn:hover {
    background: #FF5577;
}
""" % {
    "input_bg": INPUT_BG,
    "input_border": INPUT_BORDER,
    "input_border_focus": INPUT_BORDER_FOCUS,
    "input_text": INPUT_TEXT,
    "btn_primary_bg": BTN_PRIMARY_BG,
    "btn_primary_text": BTN_PRIMARY_TEXT,
    "btn_logout_bg": BTN_LOGOUT_BG,
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def create_app_icon() -> QIcon:
    """Create a simple programmatic icon: blue circle with a yellow dot."""
    size = 64
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor(GRADIENT_TOP))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(2, 2, size - 4, size - 4)
    painter.setBrush(QColor(STAR_YELLOW))
    painter.drawEllipse(size // 2 - 6, size // 2 - 6, 12, 12)
    painter.end()
    return QIcon(pixmap)


def friendly_error(exc: Exception) -> str:
    """Return a user-friendly error message."""
    msg = str(exc).lower()
    if "invalid" in msg or "auth" in msg or "password" in msg or "unauthorized" in msg:
        return "Invalid handle or app password. Please try again."
    if "network" in msg or "connect" in msg or "resolve" in msg or "timeout" in msg:
        return "Network error. Check your connection and try again."
    if "rate" in msg or "limit" in msg:
        return "Rate limited. Wait a moment and try again."
    if "expired" in msg or "token" in msg:
        return "Session expired. Please log in again."
    return f"Something went wrong: {exc}"


# ---------------------------------------------------------------------------
# Starry Background
# ---------------------------------------------------------------------------
class StarryBackground(QWidget):
    """Widget that paints a sunset gradient with small stars."""

    def __init__(self, parent=None):
        super().__init__(parent)
        rng = random.Random(42)
        self._stars = []
        for _ in range(60):
            fx = rng.random()
            fy = rng.random() * 0.75  # upper 75%
            size = rng.uniform(1, 3)
            opacity = rng.uniform(0.3, 1.0)
            color = STAR_YELLOW if rng.random() < 0.4 else STAR_WHITE
            self._stars.append((fx, fy, size, opacity, color))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        # Gradient
        grad = QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0.0, QColor(GRADIENT_TOP))
        grad.setColorAt(0.5, QColor(GRADIENT_MID))
        grad.setColorAt(1.0, QColor(GRADIENT_BOTTOM))
        painter.fillRect(self.rect(), grad)

        # Stars
        for fx, fy, size, opacity, color in self._stars:
            c = QColor(color)
            c.setAlphaF(opacity)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(c)
            painter.drawEllipse(int(fx * w), int(fy * h), int(size), int(size))

        painter.end()


# ---------------------------------------------------------------------------
# Login Page
# ---------------------------------------------------------------------------
class LoginPage(QWidget):
    login_requested = pyqtSignal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(12)

        # Title
        title = QLabel("Skypost")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setStyleSheet(
            "color: white; background: transparent;"
            "text-shadow: 0 0 12px #FFE566;"
        )
        layout.addWidget(title)

        # Subtitle
        subtitle = QLabel("~ post to the sky ~")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub_font = QFont()
        sub_font.setPointSize(11)
        sub_font.setItalic(True)
        subtitle.setFont(sub_font)
        subtitle.setStyleSheet("color: #8B7EC8; background: transparent;")
        layout.addWidget(subtitle)

        layout.addSpacing(16)

        # Handle input
        self.handle_input = QLineEdit()
        self.handle_input.setPlaceholderText("handle (e.g. alice.bsky.social)")
        self.handle_input.setFixedWidth(280)
        self.handle_input.setStyleSheet(
            self.handle_input.styleSheet()
            + f"QLineEdit {{ color: {INPUT_TEXT}; }}"
        )
        layout.addWidget(self.handle_input, alignment=Qt.AlignmentFlag.AlignCenter)

        # Password input
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("app password")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setFixedWidth(280)
        layout.addWidget(self.password_input, alignment=Qt.AlignmentFlag.AlignCenter)

        layout.addSpacing(8)

        # Login button
        self.login_btn = QPushButton("Login")
        self.login_btn.setObjectName("primaryBtn")
        self.login_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.login_btn.setFixedWidth(280)
        layout.addWidget(self.login_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        # Status
        self.status_label = QLabel("")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setWordWrap(True)
        self.status_label.setFixedWidth(300)
        self.status_label.setStyleSheet(
            f"color: {ERROR_COLOR}; background: transparent; font-size: 12px;"
        )
        self.status_label.hide()
        layout.addWidget(self.status_label, alignment=Qt.AlignmentFlag.AlignCenter)

        # Connections
        self.login_btn.clicked.connect(self._on_login)
        self.password_input.returnPressed.connect(self._on_login)

    def _on_login(self):
        handle = self.handle_input.text().strip()
        password = self.password_input.text().strip()
        if not handle or not password:
            self.show_error("Please enter both handle and app password.")
            return
        self.login_requested.emit(handle, password)

    def show_error(self, msg: str):
        self.status_label.setStyleSheet(
            f"color: {ERROR_COLOR}; background: transparent; font-size: 12px;"
        )
        self.status_label.setText(msg)
        self.status_label.show()

    def clear_status(self):
        self.status_label.hide()
        self.status_label.setText("")

    def set_logging_in(self, busy: bool):
        self.login_btn.setEnabled(not busy)
        self.login_btn.setText("Logging in..." if busy else "Login")


# ---------------------------------------------------------------------------
# Post Page
# ---------------------------------------------------------------------------
class PostPage(QWidget):
    post_requested = pyqtSignal(str)
    logout_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 16, 24, 16)
        layout.setSpacing(10)

        # Top bar
        top_bar = QHBoxLayout()
        self.handle_label = QLabel("@handle")
        self.handle_label.setStyleSheet(
            "color: white; font-size: 14px; font-weight: bold; background: transparent;"
        )
        top_bar.addWidget(self.handle_label)
        top_bar.addStretch()
        self.logout_btn = QPushButton("Logout")
        self.logout_btn.setObjectName("logoutBtn")
        self.logout_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        top_bar.addWidget(self.logout_btn)
        layout.addLayout(top_bar)

        layout.addSpacing(4)

        # Text edit
        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText("What's on your mind?")
        self.text_edit.setFixedHeight(160)
        self.text_edit.setAcceptRichText(False)
        layout.addWidget(self.text_edit)

        # Bottom bar
        bottom_bar = QHBoxLayout()
        self.char_label = QLabel("0 / 300")
        self.char_label.setStyleSheet(
            f"color: {PLACEHOLDER_COLOR}; background: transparent; font-size: 12px;"
        )
        bottom_bar.addWidget(self.char_label)
        bottom_bar.addStretch()
        self.post_btn = QPushButton("Post")
        self.post_btn.setObjectName("primaryBtn")
        self.post_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.post_btn.setEnabled(False)
        bottom_bar.addWidget(self.post_btn)
        layout.addLayout(bottom_bar)

        # Status
        self.status_label = QLabel("")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet(
            f"color: {SUCCESS_COLOR}; background: transparent; font-size: 12px;"
        )
        self.status_label.hide()
        layout.addWidget(self.status_label)

        layout.addStretch()

        # Connections
        self.text_edit.textChanged.connect(self._on_text_changed)
        self.post_btn.clicked.connect(self._on_post)
        self.logout_btn.clicked.connect(self.logout_requested.emit)

    def set_handle(self, handle: str):
        self.handle_label.setText(f"@{handle}")

    def _on_text_changed(self):
        length = len(self.text_edit.toPlainText())
        self.char_label.setText(f"{length} / {MAX_CHARS}")

        if length > MAX_CHARS:
            self.char_label.setStyleSheet(
                f"color: {ERROR_COLOR}; background: transparent;"
                "font-size: 12px; font-weight: bold;"
            )
            self.post_btn.setEnabled(False)
        elif length > WARN_CHARS:
            self.char_label.setStyleSheet(
                f"color: {ERROR_COLOR}; background: transparent; font-size: 12px;"
            )
            self.post_btn.setEnabled(True)
        elif length > 0:
            self.char_label.setStyleSheet(
                f"color: {PLACEHOLDER_COLOR}; background: transparent; font-size: 12px;"
            )
            self.post_btn.setEnabled(True)
        else:
            self.char_label.setStyleSheet(
                f"color: {PLACEHOLDER_COLOR}; background: transparent; font-size: 12px;"
            )
            self.post_btn.setEnabled(False)

    def _on_post(self):
        text = self.text_edit.toPlainText().strip()
        if text and len(text) <= MAX_CHARS:
            self.post_requested.emit(text)

    def show_success(self, msg: str):
        self.status_label.setStyleSheet(
            f"color: {SUCCESS_COLOR}; background: transparent; font-size: 12px;"
        )
        self.status_label.setText(msg)
        self.status_label.show()

    def show_error(self, msg: str):
        self.status_label.setStyleSheet(
            f"color: {ERROR_COLOR}; background: transparent; font-size: 12px;"
        )
        self.status_label.setText(msg)
        self.status_label.show()

    def clear_status(self):
        self.status_label.hide()
        self.status_label.setText("")

    def set_posting(self, busy: bool):
        self.post_btn.setEnabled(not busy)
        self.post_btn.setText("Posting..." if busy else "Post")
        self.text_edit.setReadOnly(busy)

    def clear_text(self):
        self.text_edit.clear()


# ---------------------------------------------------------------------------
# Workers (QThread)
# ---------------------------------------------------------------------------
class LoginWorker(QThread):
    succeeded = pyqtSignal(object)  # emits the Client
    failed = pyqtSignal(str)

    def __init__(self, handle: str, password: str, parent=None):
        super().__init__(parent)
        self.handle = handle
        self.password = password

    def run(self):
        try:
            client = Client()
            client.login(self.handle, self.password)
            self.succeeded.emit(client)
        except Exception as exc:
            self.failed.emit(friendly_error(exc))


class PostWorker(QThread):
    succeeded = pyqtSignal()
    failed = pyqtSignal(str)

    def __init__(self, client: Client, text: str, parent=None):
        super().__init__(parent)
        self.client = client
        self.text = text

    def run(self):
        try:
            self.client.send_post(self.text)
            self.succeeded.emit()
        except Exception as exc:
            self.failed.emit(friendly_error(exc))


# ---------------------------------------------------------------------------
# Main Window
# ---------------------------------------------------------------------------
class SkypostWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Skypost")
        self.setFixedSize(420, 520)
        self.setWindowIcon(create_app_icon())

        self.client = None
        self._worker = None

        # Background
        self.bg = StarryBackground(self)
        self.setCentralWidget(self.bg)

        # Stacked pages
        bg_layout = QVBoxLayout(self.bg)
        bg_layout.setContentsMargins(0, 0, 0, 0)

        self.stack = QStackedWidget()
        self.stack.setStyleSheet("background: transparent;")
        bg_layout.addWidget(self.stack)

        self.login_page = LoginPage()
        self.post_page = PostPage()
        self.stack.addWidget(self.login_page)
        self.stack.addWidget(self.post_page)

        # Wire signals
        self.login_page.login_requested.connect(self._do_login)
        self.post_page.post_requested.connect(self._do_post)
        self.post_page.logout_requested.connect(self._do_logout)

        # Status auto-clear timers
        self._login_timer = QTimer(self)
        self._login_timer.setSingleShot(True)
        self._login_timer.timeout.connect(self.login_page.clear_status)

        self._post_timer = QTimer(self)
        self._post_timer.setSingleShot(True)
        self._post_timer.timeout.connect(self.post_page.clear_status)

    # ---- Login -----------------------------------------------------------

    def _do_login(self, handle: str, password: str):
        self.login_page.clear_status()
        self.login_page.set_logging_in(True)

        self._worker = LoginWorker(handle, password, self)
        self._worker.succeeded.connect(self._on_login_success)
        self._worker.failed.connect(self._on_login_failed)
        self._worker.finished.connect(self._worker.deleteLater)
        self._worker.start()

    def _on_login_success(self, client: Client):
        self.client = client
        handle = self.login_page.handle_input.text().strip()
        self.post_page.set_handle(handle)
        self.login_page.set_logging_in(False)
        self.login_page.password_input.clear()
        self.login_page.clear_status()
        self.stack.setCurrentIndex(1)

    def _on_login_failed(self, msg: str):
        self.login_page.set_logging_in(False)
        self.login_page.show_error(msg)
        self._login_timer.start(5000)

    # ---- Logout ----------------------------------------------------------

    def _do_logout(self):
        self.client = None
        self.post_page.clear_text()
        self.post_page.clear_status()
        self.stack.setCurrentIndex(0)

    # ---- Post ------------------------------------------------------------

    def _do_post(self, text: str):
        if not self.client:
            self._do_logout()
            return

        self.post_page.clear_status()
        self.post_page.set_posting(True)

        self._worker = PostWorker(self.client, text, self)
        self._worker.succeeded.connect(self._on_post_success)
        self._worker.failed.connect(self._on_post_failed)
        self._worker.finished.connect(self._worker.deleteLater)
        self._worker.start()

    def _on_post_success(self):
        self.post_page.set_posting(False)
        self.post_page.clear_text()
        self.post_page.show_success("Posted!")
        self._post_timer.start(3000)

    def _on_post_failed(self, msg: str):
        self.post_page.set_posting(False)
        # Session expired -> auto logout
        if "expired" in msg.lower() or "log in" in msg.lower():
            self._do_logout()
            self.login_page.show_error("Session expired. Please log in again.")
            self._login_timer.start(5000)
        else:
            self.post_page.show_error(msg)
            self._post_timer.start(5000)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLESHEET)

    window = SkypostWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
