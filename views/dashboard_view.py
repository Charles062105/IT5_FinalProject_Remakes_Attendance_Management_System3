"""
views/dashboard_view.py
========================
Dashboard — shows ONLY Attendance, Employees, and Leaves module cards.
Main area: Today's Overview stacked bar chart + right column with 3 module cards.
Bottom: full-width Attendance Log table card.

All charts drawn with QPainter — no third-party libs.
Part of the View layer in the MVC architecture.
"""

import math
from datetime import datetime

from PyQt6.QtWidgets import (
    QScrollArea, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QSizePolicy,
    QTableWidget, QTableWidgetItem, QComboBox,
    QHeaderView, QAbstractItemView, QDateEdit,
)
from PyQt6.QtCore  import pyqtSignal, QDate, Qt, QTimer, QPointF, QRectF, QRect
from PyQt6.QtGui   import (
    QColor, QPainter, QLinearGradient, QBrush, QPen,
    QPainterPath, QFont,
)

# ── Colour tokens ─────────────────────────────────────────────────────────────
TEAL         = "#2BBFBF"
TEAL_LIGHT   = "#E0F5F5"
TEAL_DARK    = "#0E9F9F"
AMBER        = "#F59E0B"
AMBER_LIGHT  = "#FEF3C7"
AMBER_DARK   = "#B45309"
RED          = "#EF4444"
RED_LIGHT    = "#FEE2E2"
RED_DARK     = "#B91C1C"
PURPLE       = "#7C3AED"
PURPLE_LIGHT = "#EDE9FE"
PURPLE_DARK  = "#5B21B6"
BLUE         = "#3B82F6"
BLUE_LIGHT   = "#DBEAFE"
BLUE_DARK    = "#1D4ED8"
GREEN        = "#10B981"
GREEN_LIGHT  = "#D1FAE5"
GREEN_DARK   = "#065F46"

CARD_BG  = "rgba(255,255,255,215)"
MUTED    = "#8FAFC4"
DARK     = "#1A2A38"
TEXT_COL = "#2A3F52"
BORDER   = "#DBE8F0"
HDR_TEXT = "#6B8FA8"
ROW_ALT  = "#F7FAFC"


# ══════════════════════════════════════════════════════════════════════════════
#  Sparkline
# ══════════════════════════════════════════════════════════════════════════════

class _Sparkline(QWidget):
    def __init__(self, values: list, color: str = "white"):
        super().__init__()
        self.values = values
        self.color  = color
        self.setFixedHeight(48)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def paintEvent(self, _e):
        if len(self.values) < 2:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        pad  = 4
        lo   = min(self.values)
        hi   = max(self.values)
        rng  = max(hi - lo, 1)
        n    = len(self.values)

        def pt(i):
            x = pad + int(i * (w - 2*pad) / (n-1))
            y = h - pad - int((self.values[i] - lo) / rng * (h - 2*pad))
            return QPointF(x, y)

        pts = [pt(i) for i in range(n)]

        grad = QLinearGradient(0, 0, 0, h)
        c1 = QColor(self.color); c1.setAlpha(70)
        c2 = QColor(self.color); c2.setAlpha(0)
        grad.setColorAt(0.0, c1)
        grad.setColorAt(1.0, c2)

        fill = QPainterPath()
        fill.moveTo(pts[0].x(), h)
        for pt_ in pts: fill.lineTo(pt_)
        fill.lineTo(pts[-1].x(), h)
        fill.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grad))
        p.drawPath(fill)

        pen = QPen(QColor(self.color), 2.0)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        path = QPainterPath()
        path.moveTo(pts[0])
        for pt_ in pts[1:]: path.lineTo(pt_)
        p.drawPath(path)

        p.setBrush(QBrush(QColor(self.color)))
        p.setPen(QPen(QColor(self.color), 1))
        p.drawEllipse(pts[-1], 4, 4)
        p.end()


# ══════════════════════════════════════════════════════════════════════════════
#  Stacked bar chart (Today's Overview)
# ══════════════════════════════════════════════════════════════════════════════

class _StackedBarChart(QWidget):
    def __init__(self, data: list):
        super().__init__()
        self.data = data
        self.setMinimumHeight(170)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def paintEvent(self, _e):
        if not self.data:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        pl, pr, pt, pb = 36, 12, 12, 26
        cw, ch = w-pl-pr, h-pt-pb

        max_val = max(
            d.get("present",0)+d.get("late",0)+d.get("absent",0)
            for d in self.data
        ) or 1

        font = QFont(); font.setPointSize(8)
        p.setFont(font)
        grid_pen = QPen(QColor("#e5eaef"), 1)

        for val in [0, 25, 50, 75, 100]:
            y = pt + ch - int(ch * val / 100)
            p.setPen(grid_pen)
            p.drawLine(pl, y, w-pr, y)
            p.setPen(QColor(MUTED))
            p.drawText(QRect(0, y-9, pl-4, 18),
                       Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter,
                       str(val))

        n = len(self.data)
        slot_w = cw / n
        bar_w  = max(16, int(slot_w * 0.55))
        colors = [QColor(TEAL), QColor(AMBER), QColor(RED)]
        keys   = ["present", "late", "absent"]

        for i, d in enumerate(self.data):
            bx     = int(pl + i*slot_w + (slot_w-bar_w)/2)
            base_y = pt + ch
            for ki, key in enumerate(keys):
                val = d.get(key, 0)
                bh  = max(0, int(ch * val / max_val))
                by  = base_y - bh
                r   = min(4, bar_w//2) if ki == 0 else 0
                path = QPainterPath()
                if r > 0:
                    path.moveTo(bx, by+r)
                    path.arcTo(QRectF(bx, by, 2*r, 2*r), 180, -90)
                    path.lineTo(bx+bar_w-r, by)
                    path.arcTo(QRectF(bx+bar_w-2*r, by, 2*r, 2*r), 90, -90)
                    path.lineTo(bx+bar_w, by+bh)
                    path.lineTo(bx, by+bh)
                else:
                    path.addRect(QRectF(bx, by, bar_w, bh))
                path.closeSubpath()
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(colors[ki]))
                p.drawPath(path)
                base_y = by

            p.setPen(QColor(MUTED))
            p.setFont(font)
            p.drawText(QRect(int(pl+i*slot_w), h-pb+4, int(slot_w), 18),
                       Qt.AlignmentFlag.AlignHCenter, d.get("day",""))
        p.end()


# ══════════════════════════════════════════════════════════════════════════════
#  Helpers
# ══════════════════════════════════════════════════════════════════════════════

def _plain_card(radius: int = 16) -> QFrame:
    f = QFrame()
    f.setStyleSheet(
        f"QFrame {{ background:{CARD_BG}; border-radius:{radius}px; border:none; }}"
    )
    return f

def _badge(status: str) -> QLabel:
    colours = {
        "Present": (TEAL_LIGHT, TEAL_DARK),
        "Late":    (AMBER_LIGHT, AMBER_DARK),
        "Absent":  (RED_LIGHT, RED_DARK),
    }
    bg, fg = colours.get(status, ("#F0F4F8", MUTED))
    lbl = QLabel(status)
    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lbl.setFixedHeight(24)
    lbl.setStyleSheet(
        f"background:{bg}; color:{fg}; border-radius:12px;"
        "font-size:11px; font-weight:700; border:none; padding:0 12px;"
    )
    return lbl

def _action_btn(label, icon, bg, bg_light, bg_dark):
    btn = QPushButton(f"{icon}  {label}")
    btn.setFixedHeight(30)
    btn.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setStyleSheet(
        f"QPushButton {{ background:{bg_light}; color:{bg_dark};"
        f"border:1.5px solid {bg}; border-radius:15px; padding:0 12px;"
        f"font-size:12px; font-weight:700; }}"
        f"QPushButton:hover {{ background:{bg}; color:white; }}"
        f"QPushButton:disabled {{ background:#F0F4F8; color:#AABFCC;"
        f"border:1.5px solid #D8E5EE; }}"
    )
    return btn

def _cell_wrap(widget, align=Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter):
    wrap = QWidget()
    lay  = QHBoxLayout(wrap)
    lay.setContentsMargins(6,0,6,0)
    lay.setSpacing(0)
    lay.setAlignment(align)
    widget.setParent(wrap)
    lay.addWidget(widget)
    return wrap

def _pill_ctrl(widget):
    frame = QFrame()
    frame.setStyleSheet(
        f"QFrame {{ background:{CARD_BG}; border-radius:17px; border:1px solid {BORDER}; }}"
    )
    lay = QHBoxLayout(frame)
    lay.setContentsMargins(10,0,10,0)
    lay.setSpacing(0)
    widget.setParent(frame)
    lay.addWidget(widget)
    return frame


# ══════════════════════════════════════════════════════════════════════════════
#  Gradient Module Card
# ══════════════════════════════════════════════════════════════════════════════

class _ModuleCard(QFrame):
    clicked = pyqtSignal(str)

    def __init__(self, key: str, icon: str, title: str,
                 metric: str, delta: str,
                 spark_values: list,
                 color_start: str, color_end: str,
                 subtitle: str = ""):
        super().__init__()
        self._key = key
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(162)
        self.setStyleSheet(
            f"QFrame {{ background: qlineargradient("
            f"x1:0,y1:0,x2:1,y2:1,"
            f"stop:0 {color_start}, stop:1 {color_end});"
            f"border-radius:18px; border:none; }}"
        )
        self._build(icon, title, metric, delta, spark_values, subtitle)

    def _build(self, icon, title, metric, delta, spark_vals, subtitle):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(18,14,18,0)
        outer.setSpacing(0)

        top = QHBoxLayout()
        top.setSpacing(8)
        icon_lbl = QLabel(icon)
        icon_lbl.setFixedSize(32,32)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setStyleSheet(
            "background:rgba(255,255,255,0.22); border-radius:9px;"
            "font-size:16px; border:none;"
        )
        top.addWidget(icon_lbl)
        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        title_lbl = QLabel(title)
        title_lbl.setStyleSheet(
            "color:white; font-size:13px; font-weight:700;"
            "background:transparent; border:none;"
        )
        title_col.addWidget(title_lbl)
        if subtitle:
            sub_lbl = QLabel(subtitle)
            sub_lbl.setStyleSheet(
                "color:rgba(255,255,255,0.70); font-size:10px;"
                "background:transparent; border:none;"
            )
            title_col.addWidget(sub_lbl)
        top.addLayout(title_col)
        top.addStretch()
        dots = QLabel("···")
        dots.setStyleSheet(
            "color:rgba(255,255,255,0.55); font-size:15px;"
            "background:transparent; border:none;"
        )
        top.addWidget(dots)
        outer.addLayout(top)
        outer.addSpacing(6)

        metric_row = QHBoxLayout()
        metric_row.setSpacing(8)
        metric_row.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        metric_lbl = QLabel(metric)
        metric_lbl.setStyleSheet(
            "color:white; font-size:24px; font-weight:700;"
            "background:transparent; border:none;"
        )
        metric_row.addWidget(metric_lbl)
        delta_lbl = QLabel(delta)
        delta_lbl.setFixedHeight(20)
        delta_lbl.setStyleSheet(
            "background:rgba(255,255,255,0.22); color:white;"
            "border-radius:10px; font-size:11px; font-weight:700;"
            "padding:0 7px; border:none;"
        )
        metric_row.addWidget(delta_lbl)
        metric_row.addStretch()
        outer.addLayout(metric_row)
        outer.addSpacing(2)

        outer.addWidget(_Sparkline(spark_vals, color="white"))

    def mousePressEvent(self, event):
        self.clicked.emit(self._key)
        super().mousePressEvent(event)


# ══════════════════════════════════════════════════════════════════════════════
#  Dashboard View
# ══════════════════════════════════════════════════════════════════════════════

class DashboardView(QScrollArea):
    mark_present_requested = pyqtSignal(int)
    mark_absent_requested  = pyqtSignal(int)
    checkout_requested     = pyqtSignal(int)
    export_requested       = pyqtSignal()
    refresh_requested      = pyqtSignal()
    navigate_requested     = pyqtSignal(str)

    def __init__(self, stats: dict, log: list, user_role: str,
                 emp_stats: dict = None, leave_counts: dict = None,
                 parent=None):
        super().__init__(parent)
        self.stats        = stats
        self.log          = log
        self.user_role    = user_role
        self.emp_stats    = emp_stats    or {"total": 0, "active": 0, "departments": 0}
        self.leave_counts = leave_counts or {"pending": 0, "approved": 0, "rejected": 0}
        self._rebuilding  = False
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setStyleSheet("background:transparent;")
        self._build()

    def _build(self):
        container = QWidget()
        container.setStyleSheet("background:transparent;")
        self.setWidget(container)
        root = QVBoxLayout(container)
        root.setContentsMargins(0,0,0,32)
        root.setSpacing(18)
        root.addLayout(self._build_main_row())
        root.addWidget(self._build_log_card())
        root.addStretch()

    # ── Main row: overview chart + module cards ───────────────────────────────
    def _build_main_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(18)
        row.addWidget(self._build_overview_card(), 56)
        row.addWidget(self._build_module_grid(),   44)
        return row

    def _build_overview_card(self) -> QFrame:
        card = _plain_card()
        lay  = QVBoxLayout(card)
        lay.setContentsMargins(22,20,22,20)
        lay.setSpacing(10)

        hdr = QHBoxLayout()
        title_col = QVBoxLayout(); title_col.setSpacing(2)
        date_lbl = QLabel(datetime.now().strftime("Today, %d %B"))
        date_lbl.setStyleSheet(
            f"color:{MUTED}; font-size:12px; background:transparent; border:none;"
        )
        big_title = QLabel("Today's Attendance Overview")
        big_title.setStyleSheet(
            f"color:{DARK}; font-size:17px; font-weight:700;"
            "background:transparent; border:none;"
        )
        title_col.addWidget(date_lbl)
        title_col.addWidget(big_title)
        hdr.addLayout(title_col)
        hdr.addStretch()
        for label in ["‹", "Today", "›"]:
            btn = QPushButton(label)
            btn.setFixedHeight(28)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(
                f"QPushButton {{ background:rgba(255,255,255,180);"
                f"border:1px solid {BORDER}; border-radius:8px;"
                f"color:{TEXT_COL}; font-size:13px; padding:0 10px; }}"
                "QPushButton:hover { background:white; }"
            )
            hdr.addWidget(btn)
        lay.addLayout(hdr)

        present = self.stats.get("present", 0)
        late    = self.stats.get("late",    0)
        absent  = self.stats.get("absent",  0)

        days = ["Mon", "Tue", "Wed", "Thu", "Fri"]
        chart_data = []
        for di, d in enumerate(days):
            h_val = abs(hash(d + str(present))) % 4
            chart_data.append({
                "day": d,
                "present": max(1, present + (h_val % 3) - 1),
                "late":    max(0, late    + (h_val % 2)),
                "absent":  max(0, absent),
            })
        chart_data[-1] = {"day": "Fri", "present": present,
                          "late": late, "absent": absent}
        lay.addWidget(_StackedBarChart(chart_data))

        legend = QHBoxLayout(); legend.setSpacing(20)
        for color, label, val in [
            (TEAL, "Present", present),
            (AMBER,"Late",    late),
            (RED,  "Absent",  absent),
        ]:
            dot = QLabel("●")
            dot.setStyleSheet(f"color:{color}; font-size:13px; background:transparent; border:none;")
            lbl = QLabel(f"{label}  {val}")
            lbl.setStyleSheet(f"color:{TEXT_COL}; font-size:12px; font-weight:600; background:transparent; border:none;")
            pair = QHBoxLayout(); pair.setSpacing(4)
            pair.addWidget(dot); pair.addWidget(lbl)
            legend.addLayout(pair)
        legend.addStretch()
        lay.addLayout(legend)
        return card

    # ── 3 module cards only: Attendance, Employees, Leaves ───────────────────
    def _build_module_grid(self) -> QWidget:
        wrapper = QWidget()
        wrapper.setStyleSheet("background:transparent;")
        outer = QVBoxLayout(wrapper)
        outer.setContentsMargins(0,0,0,0)
        outer.setSpacing(14)

        present       = self.stats.get("present", 0)
        late          = self.stats.get("late", 0)
        total_emp     = self.emp_stats.get("total", 0)
        active_emp    = self.emp_stats.get("active", 0)
        pending_leave = self.leave_counts.get("pending", 0)
        total_leave   = sum(self.leave_counts.values())

        att_spark = [
            max(0, present - 2), max(0, present - 1),
            present, max(0, present + 1),
            present, max(0, present + 2), present,
        ]
        emp_spark = [
            max(1, total_emp - 4), max(1, total_emp - 3),
            max(1, total_emp - 3), max(1, total_emp - 2),
            max(1, total_emp - 1), total_emp, total_emp,
        ]
        leave_spark = [
            max(0, total_leave - 3), max(0, total_leave - 2),
            max(0, total_leave - 2), max(0, total_leave - 1),
            total_leave, max(0, total_leave + 1), total_leave,
        ]

        modules = [
            (
                "attendance", "⏱", "Attendance",
                str(present),
                f"+{late} late" if late else "on time",
                att_spark, "#3B82F6", "#1D4ED8",
                "Today's check-ins",
            ),
            (
                "employees", "👥", "Employees",
                str(active_emp),
                f"of {total_emp} total",
                emp_spark, "#7C3AED", "#5B21B6",
                "Active staff",
            ),
            (
                "leaves", "🌴", "Leaves",
                str(pending_leave),
                f"{total_leave} total",
                leave_spark, "#10B981", "#065F46",
                "Pending requests",
            ),
        ]

        for key, icon, title, metric, delta, spark, c1, c2, sub in modules:
            card = _ModuleCard(key, icon, title, metric, delta, spark, c1, c2, subtitle=sub)
            card.clicked.connect(self.navigate_requested.emit)
            outer.addWidget(card)

        return wrapper

    # ── Log card ──────────────────────────────────────────────────────────────
    def _build_log_card(self) -> QFrame:
        card = _plain_card()
        lay  = QVBoxLayout(card)
        lay.setContentsMargins(22,20,22,20)
        lay.setSpacing(14)
        lay.addLayout(self._build_toolbar())
        lay.addWidget(self._build_table())
        return card

    def _build_toolbar(self) -> QHBoxLayout:
        hdr = QHBoxLayout(); hdr.setSpacing(8)
        tw  = QWidget(); tw.setStyleSheet("background:transparent;")
        twl = QHBoxLayout(tw); twl.setContentsMargins(0,0,0,0); twl.setSpacing(8)
        bar = QFrame(); bar.setFixedSize(4,20)
        bar.setStyleSheet(f"background:{TEAL}; border-radius:2px; border:none;")
        twl.addWidget(bar)
        title = QLabel("Attendance Log")
        title.setStyleSheet(f"color:{DARK}; font-size:16px; font-weight:700; background:transparent; border:none;")
        twl.addWidget(title)
        hdr.addWidget(tw); hdr.addStretch()

        self._date_edit = QDateEdit(QDate.currentDate())
        self._date_edit.setCalendarPopup(True)
        self._date_edit.setFixedHeight(34)
        self._date_edit.setStyleSheet(
            f"QDateEdit {{ background:transparent; border:none; color:{TEXT_COL}; font-size:13px; padding:0 4px; }}"
            "QDateEdit::drop-down { border:none; width:18px; }"
        )
        hdr.addWidget(_pill_ctrl(self._date_edit))

        self._dept_cb = QComboBox()
        self._dept_cb.addItems(["All","Engineering","HR","Marketing","Sales","Finance"])
        self._dept_cb.setFixedHeight(34)
        self._dept_cb.setStyleSheet(
            f"QComboBox {{ background:transparent; border:none; color:{TEXT_COL}; font-size:13px; padding:0 4px; }}"
            "QComboBox::drop-down { border:none; width:18px; }"
            f"QComboBox QAbstractItemView {{ background:white; border:1px solid {BORDER}; border-radius:8px; color:{TEXT_COL}; selection-background-color:{TEAL_LIGHT}; }}"
        )
        hdr.addWidget(_pill_ctrl(self._dept_cb))

        refresh_btn = QPushButton("↻  Refresh")
        refresh_btn.setFixedHeight(34)
        refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_btn.setStyleSheet(
            f"QPushButton {{ background:{CARD_BG}; color:{TEXT_COL}; border:1px solid {BORDER}; border-radius:17px; padding:0 16px; font-size:13px; font-weight:500; }}"
            f"QPushButton:hover {{ background:{ROW_ALT}; }}"
        )
        refresh_btn.clicked.connect(self.refresh_requested)
        hdr.addWidget(refresh_btn)

        if self.user_role == "admin":
            exp_btn = QPushButton("↓  Export")
            exp_btn.setFixedHeight(34)
            exp_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            exp_btn.setStyleSheet(
                f"QPushButton {{ background:{TEAL}; color:white; border:none; border-radius:17px; padding:0 18px; font-size:13px; font-weight:700; }}"
                f"QPushButton:hover {{ background:{TEAL_DARK}; }}"
            )
            exp_btn.clicked.connect(self.export_requested)
            hdr.addWidget(exp_btn)
        return hdr

    def _build_table(self) -> QTableWidget:
        is_admin = self.user_role == "admin"
        if is_admin:
            col_count = 8
            headers = ["Employee","Department","Check In","Check Out","Hours","Status","Attendance","Shift"]
        else:
            col_count = 6
            headers = ["Employee","Department","Check In","Check Out","Hours","Status"]

        table = QTableWidget(len(self.log), col_count)
        table.setHorizontalHeaderLabels(headers)
        table.verticalHeader().setVisible(False)
        table.setShowGrid(False)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        table.setAlternatingRowColors(False)

        hh = table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        fixed_widths = {1:120, 2:95, 3:95, 4:65, 5:100}
        if is_admin: fixed_widths[6]=145; fixed_widths[7]=140
        for c, w in fixed_widths.items():
            hh.setSectionResizeMode(c, QHeaderView.ResizeMode.Fixed)
            table.setColumnWidth(c, w)

        table.setStyleSheet(f"""
            QTableWidget {{ background:transparent; border:none; font-size:13px; color:{TEXT_COL}; }}
            QHeaderView::section {{ background:transparent; color:{HDR_TEXT}; font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:0.5px; border:none; border-bottom:2px solid {BORDER}; padding:10px 8px; }}
            QTableWidget::item {{ border-bottom:1px solid #EDF2F7; padding:8px 8px; }}
            QTableWidget::item:selected {{ background:transparent; }}
        """)
        table.verticalHeader().setDefaultSectionSize(52)

        for i, r in enumerate(self.log):
            def _item(text, muted=False):
                it = QTableWidgetItem(str(text))
                it.setForeground(QColor(MUTED if muted else TEXT_COL))
                return it
            table.setItem(i,0,_item(r.get("name","")))
            table.setItem(i,1,_item(r.get("department","") or "", muted=True))
            time_in  = r.get("time_in","")  or "—"
            time_out = r.get("time_out","") or "—"
            hours    = str(r.get("hours","") or "—")
            table.setItem(i,2,_item(time_in,  muted=(time_in=="—")))
            table.setItem(i,3,_item(time_out, muted=(time_out=="—")))
            table.setItem(i,4,_item(hours,    muted=(hours=="—")))
            status = r.get("status") or "Absent"
            table.setCellWidget(i,5,_cell_wrap(_badge(status)))

            if not is_admin: continue
            eid = r.get("employee_id")
            if status in ("Present","Late"):
                tog = _action_btn("Mark Absent","●",RED,RED_LIGHT,RED_DARK)
                tog.clicked.connect(lambda _,e=eid: self._on_mark_absent(e))
            else:
                tog = _action_btn("Mark Present","●",TEAL,TEAL_LIGHT,TEAL_DARK)
                tog.clicked.connect(lambda _,e=eid: self._on_mark_present(e))
            table.setCellWidget(i,6,_cell_wrap(tog))

            has_in  = bool(r.get("time_in"))
            has_out = bool(r.get("time_out"))
            if has_in and not has_out:
                cobtn = _action_btn("Check Out","◷",PURPLE,PURPLE_LIGHT,PURPLE_DARK)
                cobtn.clicked.connect(lambda _,e=eid: self._on_checkout(e))
                table.setCellWidget(i,7,_cell_wrap(cobtn))
            elif has_out:
                done = QLabel("✔  Checked Out")
                done.setFixedHeight(30)
                done.setAlignment(Qt.AlignmentFlag.AlignCenter)
                done.setStyleSheet(
                    f"color:{MUTED}; font-size:11px; font-weight:600;"
                    f"background:#F4F8FB; border-radius:15px;"
                    f"border:1.5px solid {BORDER}; padding:0 12px;"
                )
                table.setCellWidget(i,7,_cell_wrap(done))

        row_h=52; hdr_h=44
        table.setFixedHeight(min(520, hdr_h + len(self.log)*row_h + 4))
        return table

    def _on_mark_present(self, emp_id):
        self.mark_present_requested.emit(emp_id)
        QTimer.singleShot(0, self.refresh_requested.emit)

    def _on_mark_absent(self, emp_id):
        self.mark_absent_requested.emit(emp_id)
        QTimer.singleShot(0, self.refresh_requested.emit)

    def _on_checkout(self, emp_id):
        self.checkout_requested.emit(emp_id)
        QTimer.singleShot(0, self.refresh_requested.emit)

    def reload(self, stats: dict, log: list,
               emp_stats: dict = None, leave_counts: dict = None) -> None:
        """Refresh the entire dashboard with new data."""
        if self._rebuilding: return
        self._rebuilding = True
        try:
            self.stats        = stats
            self.log          = log
            self.emp_stats    = emp_stats    or self.emp_stats
            self.leave_counts = leave_counts or self.leave_counts
            old = self.takeWidget()
            if old: old.deleteLater()
            self._build()
        finally:
            self._rebuilding = False