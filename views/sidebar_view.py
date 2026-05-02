"""
views/sidebar_view.py
======================
Modern SaaS-style sidebar for AttendPro.

Features:
  - Light theme with teal active state + left border indicator
  - Section labels (MAIN / MANAGEMENT / OTHERS)
  - Custom QPainter icons — white when active, gray otherwise
  - Hover → soft gray | Active → light teal + dark teal text
  - Animated collapsible icon-only mode
  - Badge count on Pending item
  - Bottom user card (avatar initials, name, role)
  - Emits nav_clicked(str), logout_clicked(), and profile_clicked()

Part of the View layer in the MVC architecture.
"""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QFrame, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QSizePolicy, QScrollArea,
)
from PyQt6.QtCore import (
    pyqtSignal, Qt, QSize,
    QPropertyAnimation, QEasingCurve,
)
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QBrush,
    QPixmap, QIcon, QPainterPath,
    QCursor, QFont,
)

# ── Design tokens ──────────────────────────────────────────────────────────────
PRIMARY        = "#14b8a6"
PRIMARY_DARK   = "#0f766e"
PRIMARY_BG     = "#e6fffa"
SIDEBAR_BG     = "#ffffff"
HOVER_BG       = "#f1f5f9"
BORDER_COLOR   = "#e5e7eb"
TEXT_PRIMARY   = "#1e293b"
TEXT_SECONDARY = "#334155"
TEXT_MUTED     = "#64748b"
TEXT_SECTION   = "#94a3b8"
DANGER         = "#ef4444"
DANGER_BG      = "rgba(239,68,68,0.08)"

EXPANDED_WIDTH  = 260
COLLAPSED_WIDTH = 68


# ── Icon painter helpers ───────────────────────────────────────────────────────

def _icon_color(active: bool) -> str:
    return PRIMARY_DARK if active else TEXT_MUTED


def _pen(p: QPainter, color: str, width: float = 1.6) -> None:
    pen = QPen(QColor(color), width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)


def draw_dashboard(p: QPainter, s: int, active: bool):
    c = _icon_color(active)
    _pen(p, c)
    p.drawRoundedRect(2, 3, s - 4, s - 4, 2, 2)
    p.drawLine(2, 8, s - 2, 8)
    p.drawLine(6, 1, 6, 5)
    p.drawLine(s - 6, 1, s - 6, 5)
    dot = QPen(QColor(c), 2.0)
    dot.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(dot)
    for col in [5, 9, 13]:
        for row in [11, 15]:
            p.drawPoint(col, row)


def draw_attendance(p: QPainter, s: int, active: bool):
    c = _icon_color(active)
    _pen(p, c, 1.6)
    cx, cy, r = s // 2, s // 2, s // 2 - 2
    p.drawEllipse(cx - r, cy - r, r * 2, r * 2)
    p.drawLine(cx, cy, cx, cy - r + 3)
    p.drawLine(cx, cy, cx + r - 4, cy + 3)


def draw_employees(p: QPainter, s: int, active: bool):
    c = _icon_color(active)
    _pen(p, c, 1.5)
    p.drawEllipse(4, 1, 7, 7)
    path = QPainterPath()
    path.moveTo(0, s - 1)
    path.quadTo(7, 11, 15, s - 1)
    p.drawPath(path)
    _pen(p, c, 1.2)
    p.drawEllipse(11, 2, 5, 5)
    path2 = QPainterPath()
    path2.moveTo(9, s - 1)
    path2.quadTo(13, 13, s - 1, s - 1)
    p.drawPath(path2)


def draw_reports(p: QPainter, s: int, active: bool):
    c = _icon_color(active)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(QColor(c)))
    p.drawRoundedRect(1,  s - 6,  4, 5,  1, 1)
    p.drawRoundedRect(7,  s - 10, 4, 9,  1, 1)
    p.drawRoundedRect(13, s - 15, 4, 14, 1, 1)
    _pen(p, c, 1.4)
    p.drawLine(0, s - 1, s, s - 1)


def draw_schedules(p: QPainter, s: int, active: bool):
    c = _icon_color(active)
    _pen(p, c, 1.6)
    cx, cy, r = s // 2, s // 2, s // 2 - 2
    p.drawEllipse(cx - r, cy - r, r * 2, r * 2)
    p.drawLine(cx, cy, cx, cy - r + 3)
    p.drawLine(cx, cy, cx + r - 4, cy + 3)


def draw_leaves(p: QPainter, s: int, active: bool):
    c = _icon_color(active)
    _pen(p, c, 1.5)
    path = QPainterPath()
    path.moveTo(s // 2, 1)
    path.lineTo(s - 2, 5)
    path.lineTo(s - 2, s // 2 + 2)
    path.quadTo(s // 2, s - 1, s // 2, s - 1)
    path.quadTo(2, s // 2 + 2, 2, s // 2 + 2)
    path.lineTo(2, 5)
    path.closeSubpath()
    p.drawPath(path)


def draw_pending(p: QPainter, s: int, active: bool):
    c = _icon_color(active)
    _pen(p, c, 1.5)
    p.drawEllipse(2, 1, 7, 7)
    path = QPainterPath()
    path.moveTo(0, s - 1)
    path.quadTo(6, 11, 13, s - 1)
    p.drawPath(path)
    plus = QPen(QColor(c), 2.0)
    plus.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(plus)
    p.drawLine(s - 5, 2, s - 5, s - 9)
    p.drawLine(s - 9, 6, s - 1, 6)


def draw_signout(p: QPainter, s: int, active: bool = False):
    c = DANGER
    _pen(p, c, 1.5)
    p.drawRoundedRect(1, 2, 11, 15, 1, 1)
    arr = QPen(QColor(c), 1.8)
    arr.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(arr)
    p.drawLine(9, s // 2, s - 1, s // 2)
    p.drawLine(s - 5, s // 2 - 3, s - 1, s // 2)
    p.drawLine(s - 5, s // 2 + 3, s - 1, s // 2)


def make_icon(draw_fn, size: int = 18, active: bool = False) -> QIcon:
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    draw_fn(p, size, active)
    p.end()
    return QIcon(pix)


_ICON_MAP: dict[str, callable] = {
    "dashboard":  draw_dashboard,
    "attendance": draw_attendance,
    "employees":  draw_employees,
    "reports":    draw_reports,
    "schedules":  draw_schedules,
    "leaves":     draw_leaves,
    "pending":    draw_pending,
}


# ── NavButton ─────────────────────────────────────────────────────────────────

class NavButton(QPushButton):
    def __init__(self, key: str, label: str, draw_fn, badge: int = 0):
        super().__init__()
        self.key        = key
        self.label      = label
        self.draw_fn    = draw_fn
        self.badge      = badge
        self._active    = False
        self._collapsed = False

        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setFixedHeight(42)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFlat(True)
        self._refresh()

    @property
    def active(self) -> bool:
        return self._active

    @active.setter
    def active(self, val: bool):
        self._active = val
        self._refresh()
        self.update()

    def set_collapsed(self, c: bool):
        self._collapsed = c
        self._refresh()
        self.update()

    def _refresh(self):
        if self._active:
            bg, fg, fw = PRIMARY_BG, PRIMARY_DARK, "600"
        else:
            bg, fg, fw = "transparent", TEXT_SECONDARY, "500"

        hover = "#d0faf5" if self._active else HOVER_BG
        pl    = "0px" if self._collapsed else "40px"

        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {bg};
                color: {fg};
                border: none;
                border-radius: 10px;
                font-size: 14px;
                font-weight: {fw};
                text-align: left;
                padding-left: {pl};
                padding-right: 10px;
                margin: 2px 10px;
            }}
            QPushButton:hover {{
                background-color: {hover};
            }}
        """)

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        icon_sz = 18
        if self._collapsed:
            ix = (self.width() - icon_sz) // 2
        else:
            ix = 14
        iy = (self.height() - icon_sz) // 2

        pix = QPixmap(icon_sz, icon_sz)
        pix.fill(Qt.GlobalColor.transparent)
        ip = QPainter(pix)
        ip.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.draw_fn(ip, icon_sz, self._active)
        ip.end()
        p.drawPixmap(ix, iy, pix)

        if self._active:
            border = QPen(QColor(PRIMARY), 4)
            border.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(border)
            p.drawLine(10, 8, 10, self.height() - 8)

        if self.badge > 0 and not self._collapsed:
            txt  = str(self.badge)
            bw   = max(20, len(txt) * 7 + 10)
            bh   = 18
            bx   = self.width() - bw - 20
            by   = (self.height() - bh) // 2
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(QColor(PRIMARY)))
            p.drawRoundedRect(bx, by, bw, bh, 9, 9)
            p.setPen(QPen(QColor("white")))
            f = QFont()
            f.setPixelSize(10)
            f.setWeight(QFont.Weight.Bold)
            p.setFont(f)
            p.drawText(bx, by, bw, bh, Qt.AlignmentFlag.AlignCenter, txt)

        p.end()


# ── Section label ─────────────────────────────────────────────────────────────

class SectionLabel(QLabel):
    def __init__(self, text: str):
        super().__init__(text.upper())
        self.setFixedHeight(32)
        self.setStyleSheet(f"""
            font-size: 10px;
            font-weight: 700;
            color: {TEXT_SECTION};
            letter-spacing: 1px;
            padding: 0 20px;
        """)


# ── Avatar ────────────────────────────────────────────────────────────────────

class AvatarLabel(QLabel):
    def __init__(self, initials: str, size: int = 36):
        super().__init__()
        self.setFixedSize(size, size)
        pix = QPixmap(size, size)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(QColor(PRIMARY)))
        p.drawEllipse(0, 0, size, size)
        p.setPen(QPen(QColor("white")))
        f = QFont()
        f.setPixelSize(13)
        f.setWeight(QFont.Weight.Bold)
        p.setFont(f)
        p.drawText(0, 0, size, size, Qt.AlignmentFlag.AlignCenter, initials)
        p.end()
        self.setPixmap(pix)


# ── SidebarView ───────────────────────────────────────────────────────────────

class SidebarView(QFrame):
    """
    Modern SaaS sidebar.

    Signals:
        nav_clicked(str)   — emitted with the page key
        logout_clicked()   — emitted on Sign Out click
        profile_clicked()  — emitted when the user card is clicked
    """

    # ── CHANGE 1: added profile_clicked signal ────────────────────────────────
    nav_clicked     = pyqtSignal(str)
    logout_clicked  = pyqtSignal()
    profile_clicked = pyqtSignal()

    def __init__(self, user: dict | None = None, pending_count: int = 0):
        super().__init__()
        self.user          = user or {"name": "Admin", "role": "Administrator"}
        self.pending_count = pending_count
        self._active_key   = "dashboard"
        self._buttons: dict[str, NavButton] = {}
        self._sections: list[SectionLabel]  = []
        self._collapsed    = False

        self.setObjectName("sidebar")
        self.setFixedWidth(EXPANDED_WIDTH)
        self.setStyleSheet(f"""
            QFrame#sidebar {{
                background-color: {SIDEBAR_BG};
                border-right: 1px solid {BORDER_COLOR};
            }}
        """)
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_header())
        root.addWidget(self._divider())
        root.addWidget(self._build_nav(), 1)
        root.addWidget(self._divider())
        root.addWidget(self._build_user_card())
        root.addWidget(self._divider())
        root.addWidget(self._build_signout())

        self._apply_active(self._active_key)

    def _divider(self) -> QFrame:
        d = QFrame()
        d.setFixedHeight(1)
        d.setStyleSheet(f"background: {BORDER_COLOR};")
        return d

    def _build_header(self) -> QWidget:
        w = QWidget()
        w.setFixedHeight(64)
        w.setStyleSheet("background: transparent;")
        lay = QHBoxLayout(w)
        lay.setContentsMargins(20, 0, 14, 0)

        self._logo = QLabel("AttendPro")
        self._logo.setStyleSheet(f"""
            font-size: 20px;
            font-weight: 700;
            color: {TEXT_PRIMARY};
        """)
        lay.addWidget(self._logo)
        lay.addStretch()

        self._toggle_btn = QPushButton()
        self._toggle_btn.setFixedSize(30, 30)
        self._toggle_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self._toggle_btn.setStyleSheet(f"""
            QPushButton {{
                background: {HOVER_BG};
                border: none;
                border-radius: 8px;
            }}
            QPushButton:hover {{ background: #e2e8f0; }}
        """)
        self._toggle_btn.clicked.connect(self.toggle)
        self._redraw_toggle(False)
        lay.addWidget(self._toggle_btn)
        return w

    def _build_nav(self) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        inner = QWidget()
        inner.setStyleSheet("background: transparent;")
        self._nav_lay = QVBoxLayout(inner)
        self._nav_lay.setContentsMargins(0, 8, 0, 8)
        self._nav_lay.setSpacing(0)

        self._add_section("Main")
        self._add_nav("dashboard",  "Dashboard",  draw_dashboard)
        self._add_nav("attendance", "Attendance", draw_attendance)

        self._add_section("Management")
        self._add_nav("employees", "Employees", draw_employees)
        self._add_nav("reports",   "Reports",   draw_reports)
        self._add_nav("schedules", "Schedules", draw_schedules)

        self._add_section("Others")
        self._add_nav("leaves",  "Leaves",  draw_leaves)
        self._add_nav("pending", "Pending", draw_pending, badge=self.pending_count)

        self._nav_lay.addStretch()
        scroll.setWidget(inner)
        return scroll

    def _add_section(self, title: str):
        lbl = SectionLabel(title)
        self._nav_lay.addSpacing(8)
        self._nav_lay.addWidget(lbl)
        self._sections.append(lbl)

    def _add_nav(self, key: str, label: str, draw_fn, badge: int = 0):
        btn = NavButton(key, label, draw_fn, badge=badge)
        btn.setText(f"   {label}")
        btn.clicked.connect(lambda _, k=key: self._on_nav(k))
        self._nav_lay.addWidget(btn)
        self._buttons[key] = btn

    def _build_user_card(self) -> QWidget:
        card = QWidget()
        card.setFixedHeight(64)
        card.setStyleSheet(f"""
            QWidget {{
                background: transparent;
                border-radius: 10px;
            }}
            QWidget:hover {{
                background: {HOVER_BG};
            }}
        """)
        # ── CHANGE 2: card is clickable and emits profile_clicked ─────────────
        card.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        card.setToolTip("View my profile")
        card.mousePressEvent = lambda _e: self.profile_clicked.emit()

        lay = QHBoxLayout(card)
        lay.setContentsMargins(16, 0, 16, 0)
        lay.setSpacing(10)

        name     = self.user.get("name", "Admin")
        role     = self.user.get("role", "Administrator")
        initials = "".join(p[0].upper() for p in name.split()[:2]) or "A"

        self._avatar = AvatarLabel(initials, 36)
        lay.addWidget(self._avatar)

        self._user_info = QWidget()
        self._user_info.setStyleSheet("background: transparent;")
        ilay = QVBoxLayout(self._user_info)
        ilay.setContentsMargins(0, 0, 0, 0)
        ilay.setSpacing(1)

        name_lbl = QLabel(name)
        name_lbl.setStyleSheet(
            f"font-size:13px;font-weight:600;color:{TEXT_PRIMARY};background:transparent;"
        )
        role_lbl = QLabel(role)
        role_lbl.setStyleSheet(
            f"font-size:11px;color:{TEXT_MUTED};background:transparent;"
        )
        ilay.addWidget(name_lbl)
        ilay.addWidget(role_lbl)

        lay.addWidget(self._user_info)
        lay.addStretch()

        # Arrow hint to show the card is clickable
        arrow = QLabel("›")
        arrow.setFixedSize(16, 16)
        arrow.setAlignment(Qt.AlignmentFlag.AlignCenter)
        arrow.setStyleSheet(
            f"font-size:18px;color:{TEXT_MUTED};background:transparent;"
        )
        lay.addWidget(arrow)
        self._profile_arrow = arrow

        return card

    def _build_signout(self) -> QPushButton:
        btn = QPushButton()
        btn.setFixedHeight(48)
        btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn.clicked.connect(self.logout_clicked.emit)
        self._so_btn = btn
        self._refresh_signout()
        return btn

    def _refresh_signout(self):
        if self._collapsed:
            pl, text = "0px", ""
        else:
            pl, text = "46px", "   Sign Out"

        self._so_btn.setText(text)
        self._so_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                border: none;
                color: {TEXT_MUTED};
                font-size: 14px;
                font-weight: 500;
                text-align: left;
                padding-left: {pl};
            }}
            QPushButton:hover {{
                background: {DANGER_BG};
                color: {DANGER};
            }}
        """)
        self._so_btn.setIcon(make_icon(draw_signout, 18, False))
        self._so_btn.setIconSize(QSize(18, 18))

    def toggle(self):
        self._collapsed = not self._collapsed
        target = COLLAPSED_WIDTH if self._collapsed else EXPANDED_WIDTH

        for prop in (b"minimumWidth", b"maximumWidth"):
            a = QPropertyAnimation(self, prop)
            a.setDuration(200)
            a.setStartValue(self.width())
            a.setEndValue(target)
            a.setEasingCurve(QEasingCurve.Type.InOutQuart)
            a.start()
            setattr(self, f"_anim_{prop.decode()}", a)

        self._logo.setVisible(not self._collapsed)
        self._user_info.setVisible(not self._collapsed)
        self._profile_arrow.setVisible(not self._collapsed)

        for sec in self._sections:
            sec.setVisible(not self._collapsed)

        for btn in self._buttons.values():
            btn.set_collapsed(self._collapsed)
            btn.setText("" if self._collapsed else f"   {btn.label}")

        self._refresh_signout()
        self._redraw_toggle(self._collapsed)

    def _redraw_toggle(self, collapsed: bool):
        pix = QPixmap(14, 14)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor(TEXT_MUTED), 1.8)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        if collapsed:
            p.drawLine(3, 7, 7, 3);  p.drawLine(3, 7, 7, 11)
            p.drawLine(7, 7, 11, 3); p.drawLine(7, 7, 11, 11)
        else:
            p.drawLine(10, 3, 6, 7); p.drawLine(10, 11, 6, 7)
            p.drawLine(6, 3, 2, 7);  p.drawLine(6, 11, 2, 7)
        p.end()
        self._toggle_btn.setIcon(QIcon(pix))
        self._toggle_btn.setIconSize(QSize(14, 14))

    def _apply_active(self, key: str):
        for k, btn in self._buttons.items():
            btn.active = (k == key)

    def _on_nav(self, key: str):
        self._active_key = key
        self._apply_active(key)
        self.nav_clicked.emit(key)

    def set_active(self, key: str) -> None:
        """Highlight a nav item without emitting nav_clicked."""
        self._active_key = key
        self._apply_active(key)

    def update_pending_count(self, count: int) -> None:
        """Update the badge on the Pending button at runtime."""
        self.pending_count = count
        if "pending" in self._buttons:
            self._buttons["pending"].badge = count
            self._buttons["pending"].update()