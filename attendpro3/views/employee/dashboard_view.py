"""
views/employee/dashboard_view.py
=================================
Employee Dashboard — personalized view showing only the employee's
own data. No Employees or Reports references.

Layout
------
Top row:
  LEFT  (56%)  — Today's Attendance Overview card (stacked bar chart)
  RIGHT (44%)  — 2 module cards stacked vertically, each filling half:
                   • My Schedule  (orange gradient)
                   • My Leaves    (green gradient)

Bottom:
  Full-width My Attendance Log table (employee's own records only).

All charts drawn with QPainter — no third-party libs.
Part of the View layer in the MVC architecture.
"""

from datetime import datetime

from PyQt6.QtWidgets import (
    QScrollArea, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QSizePolicy,
    QTableWidget, QTableWidgetItem,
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
ORANGE_START = "#F97316"
ORANGE_END   = "#C2410C"
GREEN_START  = "#10B981"
GREEN_END    = "#065F46"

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
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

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
            x = pad + int(i * (w - 2 * pad) / (n - 1))
            y = h - pad - int((self.values[i] - lo) / rng * (h - 2 * pad))
            return QPointF(x, y)

        pts = [pt(i) for i in range(n)]

        grad = QLinearGradient(0, 0, 0, h)
        c1 = QColor(self.color); c1.setAlpha(70)
        c2 = QColor(self.color); c2.setAlpha(0)
        grad.setColorAt(0.0, c1)
        grad.setColorAt(1.0, c2)

        fill = QPainterPath()
        fill.moveTo(pts[0].x(), h)
        for pt_ in pts:
            fill.lineTo(pt_)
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
        for pt_ in pts[1:]:
            path.lineTo(pt_)
        p.drawPath(path)

        p.setBrush(QBrush(QColor(self.color)))
        p.setPen(QPen(QColor(self.color), 1))
        p.drawEllipse(pts[-1], 4, 4)
        p.end()


# ══════════════════════════════════════════════════════════════════════════════
#  Stacked bar chart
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
        cw, ch = w - pl - pr, h - pt - pb

        max_val = max(
            d.get("present", 0) + d.get("late", 0) + d.get("absent", 0)
            for d in self.data
        ) or 1

        font = QFont()
        font.setPointSize(8)
        p.setFont(font)
        grid_pen = QPen(QColor("#e5eaef"), 1)

        for val in [0, 25, 50, 75, 100]:
            y = pt + ch - int(ch * val / 100)
            p.setPen(grid_pen)
            p.drawLine(pl, y, w - pr, y)
            p.setPen(QColor(MUTED))
            p.drawText(
                QRect(0, y - 9, pl - 4, 18),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                str(val),
            )

        n      = len(self.data)
        slot_w = cw / n
        bar_w  = max(16, int(slot_w * 0.55))
        colors = [QColor(TEAL), QColor(AMBER), QColor(RED)]
        keys   = ["present", "late", "absent"]

        for i, d in enumerate(self.data):
            bx     = int(pl + i * slot_w + (slot_w - bar_w) / 2)
            base_y = pt + ch
            for ki, key in enumerate(keys):
                val = d.get(key, 0)
                bh  = max(0, int(ch * val / max_val))
                by  = base_y - bh
                r   = min(4, bar_w // 2) if ki == 0 else 0
                path = QPainterPath()
                if r > 0:
                    path.moveTo(bx, by + r)
                    path.arcTo(QRectF(bx, by, 2 * r, 2 * r), 180, -90)
                    path.lineTo(bx + bar_w - r, by)
                    path.arcTo(QRectF(bx + bar_w - 2 * r, by, 2 * r, 2 * r), 90, -90)
                    path.lineTo(bx + bar_w, by + bh)
                    path.lineTo(bx, by + bh)
                else:
                    path.addRect(QRectF(bx, by, bar_w, bh))
                path.closeSubpath()
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(colors[ki]))
                p.drawPath(path)
                base_y = by

            p.setPen(QColor(MUTED))
            p.setFont(font)
            p.drawText(
                QRect(int(pl + i * slot_w), h - pb + 4, int(slot_w), 18),
                Qt.AlignmentFlag.AlignHCenter,
                d.get("day", ""),
            )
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
        "Absent":  (RED_LIGHT,   RED_DARK),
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


def _cell_wrap(widget, align=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter):
    wrap = QWidget()
    lay  = QHBoxLayout(wrap)
    lay.setContentsMargins(6, 0, 6, 0)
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
    lay.setContentsMargins(10, 0, 10, 0)
    lay.setSpacing(0)
    widget.setParent(frame)
    lay.addWidget(widget)
    return frame


# ══════════════════════════════════════════════════════════════════════════════
#  Gradient Module Card  — expands to fill parent height
# ══════════════════════════════════════════════════════════════════════════════

class _ModuleCard(QFrame):
    clicked = pyqtSignal(str)

    def __init__(self, key, icon, title, metric, delta,
                 spark_values, color_start, color_end, subtitle=""):
        super().__init__()
        self._key = key
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet(
            f"QFrame {{ background: qlineargradient("
            f"x1:0,y1:0,x2:1,y2:1,"
            f"stop:0 {color_start}, stop:1 {color_end});"
            f"border-radius:18px; border:none; }}"
        )
        self._build(icon, title, metric, delta, spark_values, subtitle)

    def _build(self, icon, title, metric, delta, spark_vals, subtitle):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 18, 20, 18)
        outer.setSpacing(0)

        # Top row
        top = QHBoxLayout()
        top.setSpacing(10)
        icon_lbl = QLabel(icon)
        icon_lbl.setFixedSize(38, 38)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setStyleSheet(
            "background:rgba(255,255,255,0.22); border-radius:11px;"
            "font-size:18px; border:none;"
        )
        top.addWidget(icon_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title_lbl = QLabel(title)
        title_lbl.setStyleSheet(
            "color:white; font-size:14px; font-weight:700;"
            "background:transparent; border:none;"
        )
        title_col.addWidget(title_lbl)
        if subtitle:
            sub_lbl = QLabel(subtitle)
            sub_lbl.setStyleSheet(
                "color:rgba(255,255,255,0.72); font-size:10px;"
                "background:transparent; border:none;"
            )
            title_col.addWidget(sub_lbl)
        top.addLayout(title_col)
        top.addStretch()
        dots = QLabel("···")
        dots.setStyleSheet(
            "color:rgba(255,255,255,0.55); font-size:16px;"
            "background:transparent; border:none;"
        )
        top.addWidget(dots)
        outer.addLayout(top)
        outer.addSpacing(16)

        # Metric row
        metric_row = QHBoxLayout()
        metric_row.setSpacing(10)
        metric_row.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        metric_lbl = QLabel(metric)
        metric_lbl.setStyleSheet(
            "color:white; font-size:30px; font-weight:700;"
            "background:transparent; border:none;"
        )
        metric_row.addWidget(metric_lbl)
        delta_lbl = QLabel(delta)
        delta_lbl.setFixedHeight(22)
        delta_lbl.setStyleSheet(
            "background:rgba(255,255,255,0.22); color:white;"
            "border-radius:11px; font-size:11px; font-weight:700;"
            "padding:0 9px; border:none;"
        )
        metric_row.addWidget(delta_lbl)
        metric_row.addStretch()
        outer.addLayout(metric_row)
        outer.addSpacing(10)

        # Sparkline — expands to fill remaining card height
        outer.addWidget(_Sparkline(spark_vals, color="white"), 1)

    def mousePressEvent(self, event):
        self.clicked.emit(self._key)
        super().mousePressEvent(event)


# ══════════════════════════════════════════════════════════════════════════════
#  Employee Dashboard View
# ══════════════════════════════════════════════════════════════════════════════

class DashboardView(QScrollArea):
    # Admin signals kept so main_window wiring never raises AttributeError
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

    # ── Build ─────────────────────────────────────────────────────────────────

    def _build(self):
        container = QWidget()
        container.setStyleSheet("background:transparent;")
        self.setWidget(container)
        root = QVBoxLayout(container)
        root.setContentsMargins(0, 0, 0, 32)
        root.setSpacing(18)
        root.addLayout(self._build_main_row())
        root.addWidget(self._build_log_card())
        root.addStretch()

    # ── Main row ──────────────────────────────────────────────────────────────

    def _build_main_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(18)
        row.addWidget(self._build_overview_card(), 56)
        row.addWidget(self._build_module_column(), 44)
        return row

    # ── Left: personalised overview chart ────────────────────────────────────

    def _build_overview_card(self) -> QFrame:
        card = _plain_card()
        lay  = QVBoxLayout(card)
        lay.setContentsMargins(22, 20, 22, 20)
        lay.setSpacing(10)

        hdr = QHBoxLayout()
        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        date_lbl = QLabel(datetime.now().strftime("Today, %d %B"))
        date_lbl.setStyleSheet(
            f"color:{MUTED}; font-size:12px; background:transparent; border:none;"
        )
        big_title = QLabel("My Attendance Overview")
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
        for d in days:
            h_val = abs(hash(d + str(present))) % 4
            chart_data.append({
                "day":     d,
                "present": max(1, present + (h_val % 3) - 1),
                "late":    max(0, late    + (h_val % 2)),
                "absent":  max(0, absent),
            })
        chart_data[-1] = {"day": "Fri", "present": present,
                          "late": late, "absent": absent}
        lay.addWidget(_StackedBarChart(chart_data))

        legend = QHBoxLayout()
        legend.setSpacing(20)
        for color, label, val in [
            (TEAL,  "Present", present),
            (AMBER, "Late",    late),
            (RED,   "Absent",  absent),
        ]:
            dot = QLabel("●")
            dot.setStyleSheet(
                f"color:{color}; font-size:13px; background:transparent; border:none;"
            )
            lbl = QLabel(f"{label}  {val}")
            lbl.setStyleSheet(
                f"color:{TEXT_COL}; font-size:12px; font-weight:600;"
                "background:transparent; border:none;"
            )
            pair = QHBoxLayout()
            pair.setSpacing(4)
            pair.addWidget(dot)
            pair.addWidget(lbl)
            legend.addLayout(pair)
        legend.addStretch()
        lay.addLayout(legend)
        return card

    # ── Right: My Schedule + My Leaves, filling the full column height ────────

    def _build_module_column(self) -> QWidget:
        """
        Two personalised cards stacked vertically.
        Each gets stretch=1 so they split the available height equally.
        Employees / Reports are intentionally absent.
        """
        wrapper = QWidget()
        wrapper.setStyleSheet("background:transparent;")
        col = QVBoxLayout(wrapper)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(14)

        pending_leave = self.leave_counts.get("pending", 0)
        total_leave   = sum(self.leave_counts.values())

        schedule_spark = [4, 5, 5, 6, 5, 6, 7]
        leave_spark    = [
            max(0, total_leave - 3), max(0, total_leave - 2),
            max(0, total_leave - 2), max(0, total_leave - 1),
            total_leave, max(0, total_leave + 1), total_leave,
        ]

        sched_card = _ModuleCard(
            key="schedules",
            icon="🗓",
            title="My Schedule",
            metric="7",
            delta="Active shifts",
            spark_values=schedule_spark,
            color_start=ORANGE_START,
            color_end=ORANGE_END,
            subtitle="Your upcoming shifts",
        )
        sched_card.clicked.connect(self.navigate_requested.emit)
        col.addWidget(sched_card, 1)   # stretch=1 → equal height

        leave_card = _ModuleCard(
            key="leaves",
            icon="🌴",
            title="My Leaves",
            metric=str(pending_leave),
            delta=f"{total_leave} total",
            spark_values=leave_spark,
            color_start=GREEN_START,
            color_end=GREEN_END,
            subtitle="Pending requests",
        )
        leave_card.clicked.connect(self.navigate_requested.emit)
        col.addWidget(leave_card, 1)   # stretch=1 → equal height

        return wrapper

    # ── Bottom: My Attendance Log ─────────────────────────────────────────────

    def _build_log_card(self) -> QFrame:
        card = _plain_card()
        lay  = QVBoxLayout(card)
        lay.setContentsMargins(22, 20, 22, 20)
        lay.setSpacing(14)
        lay.addLayout(self._build_toolbar())
        lay.addWidget(self._build_table())
        return card

    def _build_toolbar(self) -> QHBoxLayout:
        hdr = QHBoxLayout()
        hdr.setSpacing(8)
        tw  = QWidget()
        tw.setStyleSheet("background:transparent;")
        twl = QHBoxLayout(tw)
        twl.setContentsMargins(0, 0, 0, 0)
        twl.setSpacing(8)
        bar = QFrame()
        bar.setFixedSize(4, 20)
        bar.setStyleSheet(f"background:{TEAL}; border-radius:2px; border:none;")
        twl.addWidget(bar)
        title = QLabel("My Attendance Log")
        title.setStyleSheet(
            f"color:{DARK}; font-size:16px; font-weight:700;"
            "background:transparent; border:none;"
        )
        twl.addWidget(title)
        hdr.addWidget(tw)
        hdr.addStretch()

        self._date_edit = QDateEdit(QDate.currentDate())
        self._date_edit.setCalendarPopup(True)
        self._date_edit.setFixedHeight(34)
        self._date_edit.setStyleSheet(
            f"QDateEdit {{ background:transparent; border:none; color:{TEXT_COL};"
            "font-size:13px; padding:0 4px; }}"
            "QDateEdit::drop-down { border:none; width:18px; }"
        )
        hdr.addWidget(_pill_ctrl(self._date_edit))

        refresh_btn = QPushButton("↻  Refresh")
        refresh_btn.setFixedHeight(34)
        refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_btn.setStyleSheet(
            f"QPushButton {{ background:{CARD_BG}; color:{TEXT_COL};"
            f"border:1px solid {BORDER}; border-radius:17px; padding:0 16px;"
            "font-size:13px; font-weight:500; }}"
            f"QPushButton:hover {{ background:{ROW_ALT}; }}"
        )
        refresh_btn.clicked.connect(self.refresh_requested)
        hdr.addWidget(refresh_btn)
        return hdr

    def _build_table(self) -> QTableWidget:
        headers   = ["Date", "Check In", "Check Out", "Hours", "Status"]
        col_count = len(headers)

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
        for c, w in {1: 110, 2: 110, 3: 80, 4: 110}.items():
            hh.setSectionResizeMode(c, QHeaderView.ResizeMode.Fixed)
            table.setColumnWidth(c, w)

        table.setStyleSheet(f"""
            QTableWidget {{
                background:transparent; border:none;
                font-size:13px; color:{TEXT_COL};
            }}
            QHeaderView::section {{
                background:transparent; color:{HDR_TEXT};
                font-size:11px; font-weight:700;
                text-transform:uppercase; letter-spacing:0.5px;
                border:none; border-bottom:2px solid {BORDER};
                padding:10px 8px;
            }}
            QTableWidget::item {{
                border-bottom:1px solid #EDF2F7; padding:8px 8px;
            }}
            QTableWidget::item:selected {{ background:transparent; }}
        """)
        table.verticalHeader().setDefaultSectionSize(52)

        for i, r in enumerate(self.log):
            def _item(text, muted=False):
                it = QTableWidgetItem(str(text))
                it.setForeground(QColor(MUTED if muted else TEXT_COL))
                return it

            date_val = r.get("date",     "") or "—"
            time_in  = r.get("time_in",  "") or "—"
            time_out = r.get("time_out", "") or "—"
            hours    = str(r.get("hours", "") or "—")
            status   = r.get("status") or "Absent"

            table.setItem(i, 0, _item(date_val, muted=(date_val == "—")))
            table.setItem(i, 1, _item(time_in,  muted=(time_in  == "—")))
            table.setItem(i, 2, _item(time_out, muted=(time_out == "—")))
            table.setItem(i, 3, _item(hours,    muted=(hours    == "—")))
            table.setCellWidget(i, 4, _cell_wrap(_badge(status)))

        row_h = 52
        hdr_h = 44
        table.setFixedHeight(min(520, hdr_h + len(self.log) * row_h + 4))
        return table

    # ── Admin signal stubs (prevent AttributeError in main_window wiring) ─────

    def _on_mark_present(self, emp_id):
        self.mark_present_requested.emit(emp_id)
        QTimer.singleShot(0, self.refresh_requested.emit)

    def _on_mark_absent(self, emp_id):
        self.mark_absent_requested.emit(emp_id)
        QTimer.singleShot(0, self.refresh_requested.emit)

    def _on_checkout(self, emp_id):
        self.checkout_requested.emit(emp_id)
        QTimer.singleShot(0, self.refresh_requested.emit)

    # ── Reload ────────────────────────────────────────────────────────────────

    def reload(self, stats: dict, log: list,
               emp_stats: dict = None, leave_counts: dict = None) -> None:
        if self._rebuilding:
            return
        self._rebuilding = True
        try:
            self.stats        = stats
            self.log          = log
            self.emp_stats    = emp_stats    or self.emp_stats
            self.leave_counts = leave_counts or self.leave_counts
            old = self.takeWidget()
            if old:
                old.deleteLater()
            self._build()
        finally:
            self._rebuilding = False
