"""
views/login_view.py
===================
Login + Registration screen — purely presentation / UI.
Emits signals when the user submits credentials or registers.
Part of the View layer in the MVC architecture.
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QGraphicsDropShadowEffect,
    QComboBox, QScrollArea, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPainter, QLinearGradient, QBrush, QColor

from views.design import PRIMARY, PRIMARY_DARK, TEXT, TEXT_MUTED, DANGER


class LoginView(QWidget):
    """
    Full-screen login / registration page.

    Signals:
        login_submitted(email, password):          Emitted on Sign In.
        register_submitted(name, email, phone,
                           position, department,
                           password, confirm):     Emitted on Create Account.
    """

    login_submitted    = pyqtSignal(str, str)
    register_submitted = pyqtSignal(str, str, str, str, str, str, str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("AttendPro")
        self.setMinimumSize(900, 640)
        self._build_ui()

    # ── Background gradient ───────────────────────────────────────────────────
    def paintEvent(self, event):
        painter = QPainter(self)
        grad = QLinearGradient(0, 0, self.width(), self.height())
        grad.setColorAt(0.0, QColor("#9DC5D5"))
        grad.setColorAt(0.5, QColor("#B5CDD9"))
        grad.setColorAt(1.0, QColor("#A5C0CF"))
        painter.fillRect(self.rect(), QBrush(grad))

    # ── UI construction ───────────────────────────────────────────────────────
    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Card container
        card = QWidget()
        card.setObjectName("login-card")
        card.setFixedWidth(440)
        card.setStyleSheet(
            "QWidget#login-card { background: rgba(255,255,255,220); border-radius: 28px; }"
        )

        eff = QGraphicsDropShadowEffect()
        eff.setBlurRadius(60)
        eff.setOffset(0, 20)
        eff.setColor(QColor(43, 100, 130, 50))
        card.setGraphicsEffect(eff)

        card_lay = QVBoxLayout(card)
        card_lay.setContentsMargins(36, 32, 36, 32)
        card_lay.setSpacing(0)
        card_lay.setAlignment(Qt.AlignmentFlag.AlignTop)

        # ── Logo ──────────────────────────────────────────────────────────────
        logo_wrap = QWidget()
        logo_wrap.setFixedSize(72, 72)
        logo_wrap.setStyleSheet(f"background:{PRIMARY};border-radius:20px;")
        logo_icon = QLabel("●", logo_wrap)
        logo_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_icon.setStyleSheet("color:white;font-size:28px;background:transparent;")
        logo_icon.setGeometry(0, 0, 72, 72)

        logo_row = QHBoxLayout()
        logo_row.addStretch()
        logo_row.addWidget(logo_wrap)
        logo_row.addStretch()
        card_lay.addLayout(logo_row)
        card_lay.addSpacing(14)

        # ── Title / subtitle (will be updated on tab switch) ──────────────────
        self._title_lbl = QLabel("AttendPro")
        self._title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._title_lbl.setStyleSheet(f"font-size:26px;font-weight:700;color:{TEXT};")
        card_lay.addWidget(self._title_lbl)
        card_lay.addSpacing(4)

        self._subtitle_lbl = QLabel("Sign in to continue to your dashboard")
        self._subtitle_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._subtitle_lbl.setStyleSheet(f"color:{TEXT_MUTED};font-size:13px;")
        card_lay.addWidget(self._subtitle_lbl)
        card_lay.addSpacing(20)

        # ── Tab bar ───────────────────────────────────────────────────────────
        tab_bg = QWidget()
        tab_bg.setFixedHeight(46)
        tab_bg.setStyleSheet("background:#E8EEF2;border-radius:23px;")
        tab_layout = QHBoxLayout(tab_bg)
        tab_layout.setContentsMargins(4, 4, 4, 4)
        tab_layout.setSpacing(0)

        self._btn_login = QPushButton("Login")
        self._btn_register = QPushButton("Register")
        for btn in (self._btn_login, self._btn_register):
            btn.setFixedHeight(38)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self._btn_login.clicked.connect(lambda: self._switch_tab("login"))
        self._btn_register.clicked.connect(lambda: self._switch_tab("register"))

        tab_layout.addWidget(self._btn_login)
        tab_layout.addWidget(self._btn_register)
        card_lay.addWidget(tab_bg)
        card_lay.addSpacing(20)

        # ── Error banner ──────────────────────────────────────────────────────
        self._error_lbl = QLabel("")
        self._error_lbl.setWordWrap(True)
        self._error_lbl.setStyleSheet(f"""
            background: rgba(239,108,108,0.12);
            color: #b54444;
            border-left: 4px solid {DANGER};
            border-radius: 8px;
            padding: 10px 14px;
            font-size: 13px;
        """)
        self._error_lbl.hide()
        card_lay.addWidget(self._error_lbl)

        # ── Login panel ───────────────────────────────────────────────────────
        self._login_widget = self._build_login_panel()
        card_lay.addWidget(self._login_widget)

        # ── Register panel (scrollable) ───────────────────────────────────────
        self._register_scroll = self._build_register_panel()
        self._register_scroll.hide()
        card_lay.addWidget(self._register_scroll)

        outer.addWidget(card)

        # Initial tab state
        self._switch_tab("login")

    # ── Field style ──────────────────────────────────────────────────────────
    @staticmethod
    def _field_style():
        return f"""
            QLineEdit {{
                background: #EFF4F8;
                border: 1.5px solid rgba(43,191,191,0.18);
                border-radius: 22px;
                padding: 12px 14px 12px 44px;
                font-size: 13px;
                color: #2B3A45;
            }}
            QLineEdit:focus {{ border-color: #2BBFBF; }}
        """

    @staticmethod
    def _combo_style():
        return """
            QComboBox {
                background: #EFF4F8;
                border: 1.5px solid rgba(43,191,191,0.18);
                border-radius: 22px;
                padding: 12px 14px;
                font-size: 13px;
                color: #2B3A45;
            }
            QComboBox:focus { border-color: #2BBFBF; }
            QComboBox::drop-down { border: none; width: 24px; }
        """

    # ── Login panel builder ───────────────────────────────────────────────────
    def _build_login_panel(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        lay.addWidget(self._label("Email Address"))
        self._email = self._icon_field("✉", "admin@attendpro.com", False)
        lay.addWidget(self._email)
        lay.addSpacing(14)

        lay.addWidget(self._label("Password"))
        self._password = self._icon_field("🔒", "••••••••", True)
        self._password.returnPressed.connect(self._on_login_submit)
        lay.addWidget(self._password)
        lay.addSpacing(22)

        btn = self._action_button("→  Sign In")
        btn.clicked.connect(self._on_login_submit)
        lay.addWidget(btn)
        lay.addSpacing(14)

        hint = QLabel("Demo: admin@demo.com / password123")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setStyleSheet(f"color:{TEXT_MUTED};font-size:11px;")
        lay.addWidget(hint)

        return w

    # ── Register panel builder ────────────────────────────────────────────────
    def _build_register_panel(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFixedHeight(380)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(
            "QScrollArea { border: none; background: transparent; }"
            "QScrollBar:vertical { width: 8px; background: #E0E8EE; border-radius: 4px; }"
            "QScrollBar::handle:vertical { background: #B0C8D4; border-radius: 4px; min-height: 24px; }"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }"
        )

        inner = QWidget()
        inner.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(2, 0, 12, 0)
        lay.setSpacing(0)

        # Full Name
        lay.addWidget(self._label("Full Name *"))
        self._reg_name = self._icon_field("👤", "Juan Dela Cruz", False)
        lay.addWidget(self._reg_name)
        lay.addSpacing(12)

        # Email
        lay.addWidget(self._label("Email *"))
        self._reg_email = self._icon_field("✉", "juan@company.com", False)
        lay.addWidget(self._reg_email)
        lay.addSpacing(12)

        # Phone
        lay.addWidget(self._label("Phone *"))
        self._reg_phone = self._icon_field("📞", "+63 917 000 0000", False)
        lay.addWidget(self._reg_phone)
        lay.addSpacing(12)

        # Position
        lay.addWidget(self._label("Position *"))
        self._reg_position = self._icon_field("💼", "Senior Developer", False)
        lay.addWidget(self._reg_position)
        lay.addSpacing(12)

        # Department dropdown
        lay.addWidget(self._label("Department *"))
        self._reg_dept = QComboBox()
        self._reg_dept.addItems([
            "Engineering", "Human Resources", "Finance",
            "Marketing", "Operations", "Sales", "IT Support"
        ])
        self._reg_dept.setStyleSheet(self._combo_style())
        lay.addWidget(self._reg_dept)
        lay.addSpacing(12)

        # Password
        lay.addWidget(self._label("Password *"))
        self._reg_password = self._icon_field("🔒", "••••••••", True)
        lay.addWidget(self._reg_password)
        lay.addSpacing(12)

        # Confirm Password
        lay.addWidget(self._label("Confirm Password *"))
        self._reg_confirm = self._icon_field("🔒", "••••••••", True)
        lay.addWidget(self._reg_confirm)
        lay.addSpacing(22)

        btn = self._action_button("👤  Create Account")
        btn.clicked.connect(self._on_register_submit)
        lay.addWidget(btn)
        lay.addSpacing(8)

        scroll.setWidget(inner)
        return scroll

    # ── Helpers ───────────────────────────────────────────────────────────────
    def _icon_field(self, icon: str, placeholder: str, is_password: bool) -> QLineEdit:
        """QLineEdit with a leading emoji icon via left padding + overlay label."""
        field = QLineEdit()
        field.setPlaceholderText(placeholder)
        field.setStyleSheet(self._field_style())
        field.setFixedHeight(48)
        if is_password:
            field.setEchoMode(QLineEdit.EchoMode.Password)

        # Overlay icon
        icon_lbl = QLabel(icon, field)
        icon_lbl.setGeometry(14, 0, 24, 48)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setStyleSheet(f"color: {PRIMARY}; font-size: 14px; background: transparent;")
        icon_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        return field

    def _label(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet(f"font-size:13px;font-weight:600;margin-bottom:6px;color:{TEXT};")
        return lbl

    def _action_button(self, text: str) -> QPushButton:
        btn = QPushButton(text)
        btn.setFixedHeight(50)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(f"""
            QPushButton {{
                background: {PRIMARY};
                color: white;
                border: none;
                border-radius: 25px;
                font-size: 15px;
                font-weight: 700;
            }}
            QPushButton:hover {{ background: {PRIMARY_DARK}; }}
        """)
        return btn

    # ── Tab switching ─────────────────────────────────────────────────────────
    def _switch_tab(self, tab: str):
        active_style = f"""
            QPushButton {{
                background: {PRIMARY};
                color: white;
                border: none;
                border-radius: 19px;
                font-size: 14px;
                font-weight: 700;
            }}
        """
        inactive_style = f"""
            QPushButton {{
                background: transparent;
                color: {TEXT_MUTED};
                border: none;
                border-radius: 19px;
                font-size: 14px;
                font-weight: 500;
            }}
            QPushButton:hover {{ color: {TEXT}; }}
        """
        self.clear_error()
        if tab == "login":
            self._btn_login.setStyleSheet(active_style)
            self._btn_register.setStyleSheet(inactive_style)
            self._login_widget.show()
            self._register_scroll.hide()
            self._title_lbl.setText("AttendPro")
            self._subtitle_lbl.setText("Sign in to continue to your dashboard")
        else:
            self._btn_register.setStyleSheet(active_style)
            self._btn_login.setStyleSheet(inactive_style)
            self._login_widget.hide()
            self._register_scroll.show()
            self._title_lbl.setText("AttendPro")
            self._subtitle_lbl.setText("Create your account")

    # ── Public interface ──────────────────────────────────────────────────────
    def show_error(self, message: str) -> None:
        self._error_lbl.setText(message)
        self._error_lbl.show()

    def clear_error(self) -> None:
        self._error_lbl.hide()
        self._error_lbl.setText("")

    # ── Slots ─────────────────────────────────────────────────────────────────
    def _on_login_submit(self):
        self.clear_error()
        self.login_submitted.emit(
            self._email.text().strip(),
            self._password.text()
        )

    def _on_register_submit(self):
        self.clear_error()

        name     = self._reg_name.text().strip()
        email    = self._reg_email.text().strip()
        phone    = self._reg_phone.text().strip()
        position = self._reg_position.text().strip()
        dept     = self._reg_dept.currentText()
        pw       = self._reg_password.text()
        confirm  = self._reg_confirm.text()

        # Client-side validation
        if not all([name, email, phone, position, pw, confirm]):
            self.show_error("Please fill in all required fields.")
            return
        if "@" not in email or "." not in email:
            self.show_error("Please enter a valid email address.")
            return
        if len(pw) < 6:
            self.show_error("Password must be at least 6 characters.")
            return
        if pw != confirm:
            self.show_error("Passwords do not match.")
            return

        self.register_submitted.emit(name, email, phone, position, dept, pw, confirm)