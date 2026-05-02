"""
views/profile_panel_view.py
=============================
Slide-in Profile Panel — shown when the user clicks the user card
in the sidebar.  Renders over the content area as an animated drawer.

Displays:
  - Large avatar with initials
  - Full name, role badge
  - Contact & employment details table
  - Attendance summary (Present / Late / Absent mini-cards)
  - Edit Name / Phone inline

Signals:
  closed()                     — panel dismissed
  profile_updated(name, phone) — user saved changes

Part of the View layer in the MVC architecture.
"""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QLineEdit, QGraphicsOpacityEffect,
    QSizePolicy, QScrollArea,
)
from PyQt6.QtCore import (
    pyqtSignal, Qt, QPropertyAnimation, QEasingCurve,
    QRect, QPoint,
)
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QBrush, QPixmap,
    QFont, QLinearGradient, QCursor,
)

# ── Design tokens (match sidebar) ─────────────────────────────────────────────
PRIMARY       = "#14b8a6"
PRIMARY_DARK  = "#0f766e"
PRIMARY_BG    = "#e6fffa"
SIDEBAR_BG    = "#ffffff"
HOVER_BG      = "#f1f5f9"
BORDER_COLOR  = "#e5e7eb"
TEXT_PRIMARY  = "#1e293b"
TEXT_SECONDARY = "#334155"
TEXT_MUTED    = "#64748b"
DANGER        = "#ef4444"

PANEL_WIDTH   = 320


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_avatar(initials: str, size: int = 72) -> QPixmap:
    """Render a circular teal avatar with white initials."""
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Gradient fill
    grad = QLinearGradient(0, 0, size, size)
    grad.setColorAt(0.0, QColor("#2dd4bf"))
    grad.setColorAt(1.0, QColor(PRIMARY_DARK))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(grad))
    p.drawEllipse(0, 0, size, size)

    # Initials
    p.setPen(QPen(QColor("white")))
    f = QFont()
    f.setPixelSize(size // 3)
    f.setWeight(QFont.Weight.Bold)
    p.setFont(f)
    p.drawText(0, 0, size, size, Qt.AlignmentFlag.AlignCenter, initials)
    p.end()
    return pix


# ── Stat mini-card ────────────────────────────────────────────────────────────

class _StatCard(QFrame):
    def __init__(self, value: int, label: str, color: str):
        super().__init__()
        self.setFixedHeight(68)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setStyleSheet(f"""
            QFrame {{
                background: {color}18;
                border: 1px solid {color}40;
                border-radius: 12px;
            }}
        """)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(2)

        val_lbl = QLabel(str(value))
        val_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        val_lbl.setStyleSheet(
            f"font-size:22px;font-weight:700;color:{color};"
            "background:transparent;border:none;"
        )

        lbl_lbl = QLabel(label)
        lbl_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_lbl.setStyleSheet(
            f"font-size:10px;font-weight:600;color:{TEXT_MUTED};"
            "background:transparent;border:none;letter-spacing:0.5px;"
        )
        lay.addWidget(val_lbl)
        lay.addWidget(lbl_lbl)


# ── Detail row ────────────────────────────────────────────────────────────────

class _DetailRow(QWidget):
    def __init__(self, icon: str, label: str, value: str):
        super().__init__()
        self.setStyleSheet("background:transparent;")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 4, 0, 4)
        lay.setSpacing(10)

        icon_lbl = QLabel(icon)
        icon_lbl.setFixedWidth(20)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setStyleSheet("font-size:14px;background:transparent;")

        lbl = QLabel(label)
        lbl.setFixedWidth(90)
        lbl.setStyleSheet(
            f"font-size:11px;font-weight:600;color:{TEXT_MUTED};"
            "background:transparent;"
        )

        val = QLabel(str(value) if value else "—")
        val.setStyleSheet(
            f"font-size:12px;color:{TEXT_PRIMARY};background:transparent;"
        )
        val.setWordWrap(True)

        lay.addWidget(icon_lbl)
        lay.addWidget(lbl)
        lay.addWidget(val, 1)


# ── Profile Panel ─────────────────────────────────────────────────────────────

class ProfilePanel(QFrame):
    """
    Animated slide-in profile drawer.

    Usage:
        panel = ProfilePanel(profile_data, parent=main_window_central_widget)
        panel.show_panel()
    """

    closed          = pyqtSignal()
    profile_updated = pyqtSignal(str, str)   # (name, phone)

    def __init__(self, profile: dict, parent: QWidget | None = None):
        super().__init__(parent)
        self._profile  = profile
        self._editing  = False

        self.setObjectName("profilePanel")
        self.setFixedWidth(PANEL_WIDTH)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            QFrame#profilePanel {{
                background: {SIDEBAR_BG};
                border-left: 1px solid {BORDER_COLOR};
            }}
        """)

        # Position on the right side of the parent
        if parent:
            self.setFixedHeight(parent.height())
            self._park_offscreen()

        self._build_ui()

    # ── Construction ──────────────────────────────────────────────────────────

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_header())
        root.addWidget(self._build_divider())

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        body = QWidget()
        body.setStyleSheet("background: transparent;")
        body_lay = QVBoxLayout(body)
        body_lay.setContentsMargins(20, 20, 20, 20)
        body_lay.setSpacing(0)

        body_lay.addWidget(self._build_avatar_section())
        body_lay.addSpacing(20)
        body_lay.addWidget(self._build_divider())
        body_lay.addSpacing(16)
        body_lay.addWidget(self._build_stats())
        body_lay.addSpacing(20)
        body_lay.addWidget(self._build_divider())
        body_lay.addSpacing(16)
        body_lay.addWidget(self._build_details())
        body_lay.addSpacing(20)
        body_lay.addWidget(self._build_divider())
        body_lay.addSpacing(16)
        body_lay.addWidget(self._build_edit_section())
        body_lay.addStretch()

        scroll.setWidget(body)
        root.addWidget(scroll, 1)

    def _build_header(self) -> QWidget:
        hdr = QWidget()
        hdr.setFixedHeight(56)
        hdr.setStyleSheet("background: transparent;")
        lay = QHBoxLayout(hdr)
        lay.setContentsMargins(20, 0, 14, 0)

        title = QLabel("My Profile")
        title.setStyleSheet(
            f"font-size:16px;font-weight:700;color:{TEXT_PRIMARY};"
            "background:transparent;"
        )
        lay.addWidget(title)
        lay.addStretch()

        close_btn = QPushButton("✕")
        close_btn.setFixedSize(30, 30)
        close_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        close_btn.setStyleSheet(f"""
            QPushButton {{
                background: {HOVER_BG};
                border: none;
                border-radius: 8px;
                font-size: 13px;
                color: {TEXT_MUTED};
            }}
            QPushButton:hover {{
                background: #e2e8f0;
                color: {TEXT_PRIMARY};
            }}
        """)
        close_btn.clicked.connect(self.close_panel)
        lay.addWidget(close_btn)
        return hdr

    def _build_avatar_section(self) -> QWidget:
        w = QWidget()
        w.setStyleSheet("background:transparent;")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        lay.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        # Avatar
        initials = "".join(
            p[0].upper()
            for p in self._profile.get("name", "U").split()[:2]
        ) or "U"
        av = QLabel()
        av.setFixedSize(80, 80)
        av.setPixmap(_make_avatar(initials, 80))
        av.setAlignment(Qt.AlignmentFlag.AlignCenter)
        av.setStyleSheet("background:transparent;")
        lay.addWidget(av, alignment=Qt.AlignmentFlag.AlignHCenter)

        # Name
        name_lbl = QLabel(self._profile.get("name", "—"))
        name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_lbl.setStyleSheet(
            f"font-size:17px;font-weight:700;color:{TEXT_PRIMARY};"
            "background:transparent;"
        )
        lay.addWidget(name_lbl)

        # Role badge
        role = self._profile.get("role", "employee").capitalize()
        role_color = PRIMARY_DARK if role.lower() == "admin" else "#6366f1"
        badge = QLabel(role)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setFixedHeight(22)
        badge.setStyleSheet(f"""
            background: {role_color}18;
            color: {role_color};
            border: 1px solid {role_color}40;
            border-radius: 11px;
            font-size: 11px;
            font-weight: 700;
            padding: 0 12px;
        """)
        lay.addWidget(badge, alignment=Qt.AlignmentFlag.AlignHCenter)

        # Position subtitle
        pos = self._profile.get("position", "")
        dept = self._profile.get("department", "")
        subtitle = " · ".join(filter(None, [pos, dept])) or "—"
        sub_lbl = QLabel(subtitle)
        sub_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub_lbl.setStyleSheet(
            f"font-size:12px;color:{TEXT_MUTED};background:transparent;"
        )
        lay.addWidget(sub_lbl)

        return w

    def _build_stats(self) -> QWidget:
        w = QWidget()
        w.setStyleSheet("background:transparent;")
        lay = QHBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        present = self._profile.get("total_present", 0)
        late    = self._profile.get("total_late", 0)
        absent  = self._profile.get("total_absent", 0)

        lay.addWidget(_StatCard(present, "Present", "#22c55e"))
        lay.addWidget(_StatCard(late,    "Late",    "#f59e0b"))
        lay.addWidget(_StatCard(absent,  "Absent",  "#ef4444"))
        return w

    def _build_details(self) -> QWidget:
        w = QWidget()
        w.setStyleSheet("background:transparent;")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        section_lbl = QLabel("DETAILS")
        section_lbl.setStyleSheet(
            f"font-size:10px;font-weight:700;color:{TEXT_MUTED};"
            "letter-spacing:1.2px;background:transparent;margin-bottom:8px;"
        )
        lay.addWidget(section_lbl)
        lay.addSpacing(8)

        rows = [
            ("✉️", "Email",      self._profile.get("email", "—")),
            ("📞", "Phone",      self._profile.get("phone", "—")),
            ("🏢", "Department", self._profile.get("department", "—")),
            ("💼", "Position",   self._profile.get("position", "—")),
            ("📅", "Joined",     self._profile.get("join_date", "—")[:10]
                                  if self._profile.get("join_date", "—") != "—"
                                  else "—"),
            ("🟢", "Status",     self._profile.get("status", "active").capitalize()),
        ]

        for icon, label, value in rows:
            lay.addWidget(_DetailRow(icon, label, value))

        return w

    def _build_edit_section(self) -> QWidget:
        """Inline edit fields for Name and Phone."""
        w = QWidget()
        w.setStyleSheet("background:transparent;")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        section_lbl = QLabel("EDIT PROFILE")
        section_lbl.setStyleSheet(
            f"font-size:10px;font-weight:700;color:{TEXT_MUTED};"
            "letter-spacing:1.2px;background:transparent;margin-bottom:4px;"
        )
        lay.addWidget(section_lbl)
        lay.addSpacing(4)

        field_style = f"""
            QLineEdit {{
                background: {HOVER_BG};
                border: 1px solid {BORDER_COLOR};
                border-radius: 8px;
                padding: 8px 12px;
                font-size: 13px;
                color: {TEXT_PRIMARY};
            }}
            QLineEdit:focus {{
                border-color: {PRIMARY};
                background: white;
            }}
        """

        self._name_edit = QLineEdit(self._profile.get("name", ""))
        self._name_edit.setPlaceholderText("Full name")
        self._name_edit.setStyleSheet(field_style)
        self._name_edit.setFixedHeight(38)

        self._phone_edit = QLineEdit(
            self._profile.get("phone", "") if self._profile.get("phone") != "—" else ""
        )
        self._phone_edit.setPlaceholderText("Phone number")
        self._phone_edit.setStyleSheet(field_style)
        self._phone_edit.setFixedHeight(38)

        lay.addWidget(self._name_label("Name"))
        lay.addWidget(self._name_edit)
        lay.addSpacing(4)
        lay.addWidget(self._name_label("Phone"))
        lay.addWidget(self._phone_edit)
        lay.addSpacing(12)

        # Save button
        self._save_btn = QPushButton("Save Changes")
        self._save_btn.setFixedHeight(38)
        self._save_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self._save_btn.setStyleSheet(f"""
            QPushButton {{
                background: {PRIMARY};
                color: white;
                border: none;
                border-radius: 10px;
                font-size: 13px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background: {PRIMARY_DARK};
            }}
            QPushButton:pressed {{
                background: #0d9488;
            }}
        """)
        self._save_btn.clicked.connect(self._on_save)
        lay.addWidget(self._save_btn)

        # Status message
        self._status_lbl = QLabel("")
        self._status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._status_lbl.setStyleSheet(
            "font-size:11px;background:transparent;color:#22c55e;"
        )
        lay.addWidget(self._status_lbl)

        return w

    def _name_label(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet(
            f"font-size:11px;font-weight:600;color:{TEXT_MUTED};"
            "background:transparent;"
        )
        return lbl

    def _build_divider(self) -> QFrame:
        d = QFrame()
        d.setFixedHeight(1)
        d.setStyleSheet(f"background:{BORDER_COLOR};")
        return d

    # ── Save logic ────────────────────────────────────────────────────────────

    def _on_save(self):
        name  = self._name_edit.text().strip()
        phone = self._phone_edit.text().strip()
        if not name:
            self._status_lbl.setStyleSheet(
                f"font-size:11px;background:transparent;color:{DANGER};"
            )
            self._status_lbl.setText("Name cannot be empty.")
            return

        self.profile_updated.emit(name, phone)
        self._status_lbl.setStyleSheet(
            "font-size:11px;background:transparent;color:#22c55e;"
        )
        self._status_lbl.setText("✅ Profile updated!")

    # ── Animation ─────────────────────────────────────────────────────────────

    def _park_offscreen(self):
        if self.parent():
            pw = self.parent().width()
            self.move(pw, 0)          # completely off right edge

    def show_panel(self):
        """Slide the panel in from the right."""
        if self.parent():
            ph = self.parent().height()
            pw = self.parent().width()
            self.setFixedHeight(ph)
            self.move(pw, 0)           # start off-screen
        self.raise_()
        self.show()

        target_x = self.parent().width() - PANEL_WIDTH if self.parent() else 0
        self._anim = QPropertyAnimation(self, b"pos")
        self._anim.setDuration(280)
        self._anim.setStartValue(self.pos())
        self._anim.setEndValue(QPoint(target_x, 0))
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.start()

    def close_panel(self):
        """Slide the panel back out to the right."""
        if self.parent():
            end_x = self.parent().width()
        else:
            end_x = self.x() + PANEL_WIDTH + 20

        self._anim_out = QPropertyAnimation(self, b"pos")
        self._anim_out.setDuration(240)
        self._anim_out.setStartValue(self.pos())
        self._anim_out.setEndValue(QPoint(end_x, 0))
        self._anim_out.setEasingCurve(QEasingCurve.Type.InCubic)
        self._anim_out.finished.connect(self.hide)
        self._anim_out.finished.connect(self.closed.emit)
        self._anim_out.start()