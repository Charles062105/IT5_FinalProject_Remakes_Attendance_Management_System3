"""
views/employee_sidebar_view.py
===============================
Employee-specific sidebar for AttendPro.

Displays only the pages relevant to an employee role:
  MAIN      — Dashboard, Attendance
  MY SPACE  — My Schedule, My Leaves

Design is visually identical to the admin sidebar (same tokens,
NavButton, SectionLabel, AvatarLabel) but is a separate class so
admin-only items (Employees, Reports, Pending) are never rendered
in the employee context — not just hidden, but completely absent.

Signals:
    nav_clicked(str)   — emitted with the page key on nav click
    logout_clicked()   — emitted when Sign Out is clicked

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

# ── Re-use every icon painter and helper from the shared sidebar module ───────
# This avoids duplicating ~150 lines of QPainter code.
from views.sidebar_view import (
    # Design tokens
    PRIMARY, PRIMARY_DARK, PRIMARY_BG,
    SIDEBAR_BG, HOVER_BG, BORDER_COLOR,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED, TEXT_SECTION,
    DANGER, DANGER_BG,
    EXPANDED_WIDTH, COLLAPSED_WIDTH,
    # Helpers
    _pen, make_icon,
    # Icon painters needed for employee nav
    draw_dashboard, draw_attendance, draw_schedules, draw_leaves,
    draw_signout,
    # Reusable widgets
    NavButton, SectionLabel, AvatarLabel,
)


# ── EmployeeSidebarView ───────────────────────────────────────────────────────

class EmployeeSidebarView(QFrame):
    """
    Sidebar tailored for the Employee role.

    Nav items
    ---------
    MAIN
        dashboard   — Dashboard overview
        attendance  — Personal time-in / time-out + history

    MY SPACE
        schedules   — View own shift schedule
        leaves      — Apply for leave / track requests

    The sidebar supports the same collapse/expand animation as the
    admin sidebar. It emits nav_clicked(str) and logout_clicked().
    """

    nav_clicked     = pyqtSignal(str)
    logout_clicked  = pyqtSignal()
    profile_clicked = pyqtSignal()

    # Employee nav definition — (key, label, icon_draw_fn)
    _NAV_ITEMS: list[tuple[str, str, callable]] = [
        # MAIN section
        ("dashboard",  "Dashboard",  draw_dashboard),
        ("attendance", "Attendance", draw_attendance),
        # MY SPACE section
        ("schedules",  "My Schedule", draw_schedules),
        ("leaves",     "My Leaves",   draw_leaves),
    ]

    # Section break: items at or after this index go into "MY SPACE"
    _MY_SPACE_START = 2

    def __init__(self, user: dict | None = None):
        super().__init__()
        self.user        = user or {"name": "Employee", "role": "employee"}
        self._active_key = "dashboard"
        self._buttons: dict[str, NavButton] = {}
        self._sections: list[SectionLabel]  = []
        self._collapsed  = False

        self.setObjectName("sidebar")
        self.setFixedWidth(EXPANDED_WIDTH)
        self.setStyleSheet(f"""
            QFrame#sidebar {{
                background-color: {SIDEBAR_BG};
                border-right: 1px solid {BORDER_COLOR};
            }}
        """)
        self._build_ui()

    # ── Construction ──────────────────────────────────────────────────────────

    def _build_ui(self) -> None:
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

        # ── MAIN ──────────────────────────────────────────────────────────────
        self._add_section("Main")
        self._add_nav("dashboard",  "Dashboard",  draw_dashboard)
        self._add_nav("attendance", "Attendance", draw_attendance)

        # ── MY SPACE ──────────────────────────────────────────────────────────
        self._add_section("My Space")
        self._add_nav("schedules", "My Schedule", draw_schedules)
        self._add_nav("leaves",    "My Leaves",   draw_leaves)

        self._nav_lay.addStretch()
        scroll.setWidget(inner)
        return scroll

    def _add_section(self, title: str) -> None:
        lbl = SectionLabel(title)
        self._nav_lay.addSpacing(8)
        self._nav_lay.addWidget(lbl)
        self._sections.append(lbl)

    def _add_nav(self, key: str, label: str, draw_fn, badge: int = 0) -> None:
        btn = NavButton(key, label, draw_fn, badge=badge)
        btn.setText(f"   {label}")
        btn.clicked.connect(lambda _, k=key: self._on_nav(k))
        self._nav_lay.addWidget(btn)
        self._buttons[key] = btn

    def _build_user_card(self) -> QWidget:
        card = QWidget()
        card.setFixedHeight(64)
        card.setStyleSheet("background: transparent;")
        lay = QHBoxLayout(card)
        lay.setContentsMargins(16, 0, 16, 0)
        lay.setSpacing(10)

        name     = self.user.get("name", "Employee")
        role_str = self.user.get("role", "employee").capitalize()
        initials = "".join(p[0].upper() for p in name.split()[:2]) or "E"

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
        role_lbl = QLabel(role_str)
        role_lbl.setStyleSheet(
            f"font-size:11px;color:{TEXT_MUTED};background:transparent;"
        )
        ilay.addWidget(name_lbl)
        ilay.addWidget(role_lbl)

        lay.addWidget(self._user_info)
        lay.addStretch()
        card.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        card.mousePressEvent = lambda _e: self.profile_clicked.emit()
        return card

    def _build_signout(self) -> QPushButton:
        btn = QPushButton()
        btn.setFixedHeight(48)
        btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn.clicked.connect(self.logout_clicked.emit)
        self._so_btn = btn
        self._refresh_signout()
        return btn

    def _refresh_signout(self) -> None:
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

    # ── Collapse / Expand ─────────────────────────────────────────────────────

    def toggle(self) -> None:
        """Animate sidebar between expanded (260 px) and collapsed (68 px)."""
        self._collapsed = not self._collapsed
        target = COLLAPSED_WIDTH if self._collapsed else EXPANDED_WIDTH

        for prop in (b"minimumWidth", b"maximumWidth"):
            a = QPropertyAnimation(self, prop)
            a.setDuration(200)
            a.setStartValue(self.width())
            a.setEndValue(target)
            a.setEasingCurve(QEasingCurve.Type.InOutQuart)
            a.start()
            setattr(self, f"_anim_{prop.decode()}", a)  # keep reference

        self._logo.setVisible(not self._collapsed)
        self._user_info.setVisible(not self._collapsed)

        for sec in self._sections:
            sec.setVisible(not self._collapsed)

        for btn in self._buttons.values():
            btn.set_collapsed(self._collapsed)
            btn.setText("" if self._collapsed else f"   {btn.label}")

        self._refresh_signout()
        self._redraw_toggle(self._collapsed)

    def _redraw_toggle(self, collapsed: bool) -> None:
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
            p.drawLine(10, 3, 6, 7);  p.drawLine(10, 11, 6, 7)
            p.drawLine(6, 3, 2, 7);   p.drawLine(6, 11, 2, 7)
        p.end()
        self._toggle_btn.setIcon(QIcon(pix))
        self._toggle_btn.setIconSize(QSize(14, 14))

    # ── Active state ──────────────────────────────────────────────────────────

    def _apply_active(self, key: str) -> None:
        for k, btn in self._buttons.items():
            btn.active = (k == key)

    def _on_nav(self, key: str) -> None:
        self._active_key = key
        self._apply_active(key)
        self.nav_clicked.emit(key)

    # ── Public API ────────────────────────────────────────────────────────────

    def set_active(self, key: str) -> None:
        """Highlight a nav item without emitting nav_clicked."""
        self._active_key = key
        self._apply_active(key)
