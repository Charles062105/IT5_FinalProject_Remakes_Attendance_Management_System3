"""
views/reports_view.py
======================
Reports / Analytics page — redesigned to match the reference screenshot.

Layout:
  - Row of 4 stat cards (Avg Attendance, Total Employees, Avg Hours/Day, Absent Today)
  - Side-by-side: Monthly Attendance bar chart  |  Department Distribution donut
  - Full-width: Weekly Attendance Trend line chart  +  Export Report button

Charts are drawn with QPainter (no third-party libs required).
Part of the View layer in the MVC architecture.
"""

import math
import csv
import os
from datetime import datetime

from PyQt6.QtWidgets import (
    QScrollArea, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QFrame, QPushButton, QSizePolicy, QFileDialog,
    QComboBox, QMessageBox,
)
from PyQt6.QtCore  import Qt, QRect, QRectF, QPointF, QSize
from PyQt6.QtGui   import (
    QPainter, QColor, QPen, QBrush, QLinearGradient,
    QPainterPath, QFont, QFontMetrics,
)

from views.design import PRIMARY, TEXT, TEXT_MUTED, WARNING, DANGER


# ── palette ───────────────────────────────────────────────────────────────────
PRIMARY_HEX   = "#2BBFBF"
SALMON        = "#FF7E7E"
ORANGE        = "#FFAD5C"
PURPLE        = "#A78BFA"
GREEN         = "#34D399"
PINK          = "#FB7185"
CARD_BG       = "rgba(255,255,255,210)"
CARD_RADIUS   = 16

DEPT_COLORS = [PRIMARY_HEX, ORANGE, PURPLE, GREEN, PINK, "#60A5FA"]


# ══════════════════════════════════════════════════════════════════════════════
#  Stat Card
# ══════════════════════════════════════════════════════════════════════════════

class _StatCard(QFrame):
    def __init__(self, icon: str, label: str, value: str,
                 badge: str, badge_positive: bool, icon_bg: str):
        super().__init__()
        self.setStyleSheet(
            f"QFrame {{ background: rgba(255,255,255,210); border-radius: {CARD_RADIUS}px;"
            "border: none; }}"
        )
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(120)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(6)

        # Top row: icon + badge
        top = QHBoxLayout()
        top.setSpacing(0)

        icon_lbl = QLabel(icon)
        icon_lbl.setFixedSize(36, 36)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setStyleSheet(
            f"background: {icon_bg}; border-radius: 10px; font-size: 16px;"
        )
        top.addWidget(icon_lbl)
        top.addStretch()

        badge_color = "#16a34a" if badge_positive else "#dc2626"
        badge_bg    = "rgba(22,163,74,0.1)" if badge_positive else "rgba(220,38,38,0.1)"
        badge_lbl = QLabel(badge)
        badge_lbl.setStyleSheet(
            f"background: {badge_bg}; color: {badge_color};"
            "border-radius: 8px; font-size: 11px; font-weight: 700;"
            "padding: 2px 8px;"
        )
        top.addWidget(badge_lbl)
        lay.addLayout(top)

        # Label
        lbl = QLabel(label)
        lbl.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px; font-weight: 500;")
        lay.addWidget(lbl)

        # Value
        val = QLabel(value)
        val.setStyleSheet(f"color: {TEXT}; font-size: 24px; font-weight: 700;")
        lay.addWidget(val)


# ══════════════════════════════════════════════════════════════════════════════
#  Bar Chart  (Monthly Attendance)
# ══════════════════════════════════════════════════════════════════════════════

class _BarChart(QWidget):
    """Custom-painted vertical bar chart."""

    def __init__(self, data: list[dict]):
        """data: [{'month': 'Jan', 'rate': 85}, ...]"""
        super().__init__()
        self.data = data
        self.setMinimumHeight(260)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def paintEvent(self, event):
        if not self.data:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        pad_l, pad_r, pad_t, pad_b = 44, 16, 16, 36
        chart_w = w - pad_l - pad_r
        chart_h = h - pad_t - pad_b

        # Grid lines + Y labels
        grid_pen = QPen(QColor("#e5eaef"), 1)
        p.setPen(grid_pen)
        font = QFont()
        font.setPointSize(9)
        p.setFont(font)
        p.setPen(QColor(TEXT_MUTED))

        for i, val in enumerate([0, 25, 50, 75, 100]):
            y = pad_t + chart_h - int(chart_h * val / 100)
            p.setPen(grid_pen)
            p.drawLine(pad_l, y, w - pad_r, y)
            p.setPen(QColor(TEXT_MUTED))
            p.drawText(QRect(0, y - 10, pad_l - 6, 20),
                       Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                       str(val))

        # Bars
        n = len(self.data)
        slot_w = chart_w / n
        bar_w  = max(20, int(slot_w * 0.45))

        bar_color = QColor(SALMON)
        for i, d in enumerate(self.data):
            rate = min(100, max(0, d.get("rate", 0)))
            bh   = int(chart_h * rate / 100)
            bx   = int(pad_l + i * slot_w + (slot_w - bar_w) / 2)
            by   = pad_t + chart_h - bh

            # Rounded-top bar via QPainterPath
            path = QPainterPath()
            r    = min(6, bar_w // 2)
            path.moveTo(bx, by + r)
            path.arcTo(QRectF(bx, by, 2*r, 2*r), 180, -90)
            path.lineTo(bx + bar_w - r, by)
            path.arcTo(QRectF(bx + bar_w - 2*r, by, 2*r, 2*r), 90, -90)
            path.lineTo(bx + bar_w, by + bh)
            path.lineTo(bx, by + bh)
            path.closeSubpath()

            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(bar_color))
            p.drawPath(path)

            # X label
            p.setPen(QColor(TEXT_MUTED))
            p.setFont(font)
            p.drawText(
                QRect(int(pad_l + i * slot_w), h - pad_b + 4, int(slot_w), 20),
                Qt.AlignmentFlag.AlignHCenter,
                d.get("month", "")
            )

        p.end()


# ══════════════════════════════════════════════════════════════════════════════
#  Donut Chart  (Department Distribution)
# ══════════════════════════════════════════════════════════════════════════════

class _DonutChart(QWidget):
    def __init__(self, dept_data: list[dict]):
        """dept_data: [{'name': 'Engineering', 'count': 12}, ...]"""
        super().__init__()
        self.dept_data = dept_data
        self.setMinimumHeight(200)
        self.setFixedHeight(200)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def paintEvent(self, event):
        if not self.dept_data:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        total = sum(d.get("count", 0) for d in self.dept_data) or 1
        cx    = self.width() // 2
        cy    = self.height() // 2
        outer = min(cx, cy) - 10
        inner = int(outer * 0.52)

        angle = 90.0
        for i, d in enumerate(self.dept_data):
            span  = 360.0 * d.get("count", 0) / total
            color = QColor(DEPT_COLORS[i % len(DEPT_COLORS)])
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(color))

            path = QPainterPath()
            rect = QRectF(cx - outer, cy - outer, outer * 2, outer * 2)
            path.moveTo(cx + outer * math.cos(math.radians(-angle)),
                        cy + outer * math.sin(math.radians(-angle)))
            path.arcTo(rect, angle, -span)

            # Inner arc (donut hole)
            inner_rect = QRectF(cx - inner, cy - inner, inner * 2, inner * 2)
            path.arcTo(inner_rect, angle - span, span)
            path.closeSubpath()
            p.drawPath(path)
            angle += span

        # White center circle for clean donut
        p.setBrush(QBrush(QColor("white")))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(cx, cy), inner - 2, inner - 2)
        p.end()


# ══════════════════════════════════════════════════════════════════════════════
#  Line Chart  (Weekly Attendance Trend)
# ══════════════════════════════════════════════════════════════════════════════

class _LineChart(QWidget):
    def __init__(self, data: list[dict]):
        """data: [{'day': 'Mon', 'rate': 95}, ...]"""
        super().__init__()
        self.data = data
        self.setMinimumHeight(220)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def paintEvent(self, event):
        if not self.data:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        pad_l, pad_r, pad_t, pad_b = 44, 16, 16, 36
        chart_w = w - pad_l - pad_r
        chart_h = h - pad_t - pad_b

        font = QFont()
        font.setPointSize(9)
        p.setFont(font)

        # Grid + Y labels
        grid_pen = QPen(QColor("#e5eaef"), 1)
        for val in [0, 25, 50, 75, 100]:
            y = pad_t + chart_h - int(chart_h * val / 100)
            p.setPen(grid_pen)
            p.drawLine(pad_l, y, w - pad_r, y)
            p.setPen(QColor(TEXT_MUTED))
            p.drawText(QRect(0, y - 10, pad_l - 6, 20),
                       Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                       str(val))

        if len(self.data) < 2:
            p.end()
            return

        n = len(self.data)
        def pt(i):
            rate = min(100, max(0, self.data[i].get("rate", 0)))
            x = pad_l + int(i * chart_w / (n - 1))
            y = pad_t + chart_h - int(chart_h * rate / 100)
            return QPointF(x, y)

        points = [pt(i) for i in range(n)]

        # Gradient fill under line
        grad = QLinearGradient(0, pad_t, 0, pad_t + chart_h)
        grad.setColorAt(0.0, QColor(PRIMARY_HEX + "55"))
        grad.setColorAt(1.0, QColor(PRIMARY_HEX + "00"))

        fill = QPainterPath()
        fill.moveTo(points[0].x(), pad_t + chart_h)
        for pt_ in points:
            fill.lineTo(pt_)
        fill.lineTo(points[-1].x(), pad_t + chart_h)
        fill.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(grad))
        p.drawPath(fill)

        # Line
        line_pen = QPen(QColor(PRIMARY_HEX), 2.5)
        line_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        line_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(line_pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        path = QPainterPath()
        path.moveTo(points[0])
        for pt_ in points[1:]:
            path.lineTo(pt_)
        p.drawPath(path)

        # Dots
        p.setBrush(QBrush(QColor(PRIMARY_HEX)))
        p.setPen(QPen(QColor("white"), 2))
        for pt_ in points:
            p.drawEllipse(pt_, 5, 5)

        # X labels
        p.setPen(QColor(TEXT_MUTED))
        p.setFont(font)
        for i, d in enumerate(self.data):
            x = pad_l + int(i * chart_w / (n - 1))
            p.drawText(
                QRect(x - 24, h - pad_b + 4, 48, 20),
                Qt.AlignmentFlag.AlignHCenter,
                d.get("day", "")
            )

        p.end()


# ══════════════════════════════════════════════════════════════════════════════
#  Chart card wrapper
# ══════════════════════════════════════════════════════════════════════════════

def _chart_card() -> tuple[QFrame, QVBoxLayout]:
    card = QFrame()
    card.setStyleSheet(
        f"QFrame {{ background: rgba(255,255,255,210); border-radius: {CARD_RADIUS}px;"
        "border: none; }}"
    )
    card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    lay = QVBoxLayout(card)
    lay.setContentsMargins(22, 20, 22, 20)
    lay.setSpacing(12)
    return card, lay


def _card_title(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setStyleSheet(f"color: {TEXT}; font-size: 15px; font-weight: 700;")
    return lbl


# ══════════════════════════════════════════════════════════════════════════════
#  Main View
# ══════════════════════════════════════════════════════════════════════════════

class ReportsView(QScrollArea):
    def __init__(self, summary: dict, monthly: list[dict]):
        super().__init__()
        self.summary = summary
        self.monthly = monthly
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._build()

    # ── build ─────────────────────────────────────────────────────────────────
    def _build(self):
        container = QWidget()
        container.setStyleSheet("background: transparent;")
        self.setWidget(container)

        root = QVBoxLayout(container)
        root.setContentsMargins(0, 0, 0, 32)
        root.setSpacing(20)

        # ── 1. Stat cards row ─────────────────────────────────────────────────
        avg_att  = self.summary.get("avg_attendance", 0)
        total_emp= self.summary.get("total_employees", 0)
        avg_hrs  = self.summary.get("avg_hours", 0)
        absent   = self.summary.get("absent_today", 0)

        cards_row = QHBoxLayout()
        cards_row.setSpacing(16)
        cards_row.addWidget(_StatCard(
            "📈", "Avg Attendance", f"{avg_att}%",
            "+5.2%", True, "rgba(43,191,191,0.12)"
        ))
        cards_row.addWidget(_StatCard(
            "👥", "Total Employees", str(total_emp),
            "+2", True, "rgba(43,191,191,0.12)"
        ))
        cards_row.addWidget(_StatCard(
            "🕐", "Avg Hours/Day", f"{avg_hrs}h",
            "-1.5%", False, "rgba(245,158,11,0.12)"
        ))
        cards_row.addWidget(_StatCard(
            "📅", "Absent Today", str(absent),
            "+3", False, "rgba(239,68,68,0.12)"
        ))
        root.addLayout(cards_row)

        # ── 2. Bar chart  |  Donut chart ──────────────────────────────────────
        mid_row = QHBoxLayout()
        mid_row.setSpacing(20)

        # — Bar chart card —
        bar_card, bar_lay = _chart_card()
        bar_card.setFixedHeight(340)

        bar_top = QHBoxLayout()
        bar_top.addWidget(_card_title("Monthly Attendance"))
        bar_top.addStretch()

        period_combo = QComboBox()
        period_combo.addItems(["Monthly", "Weekly", "Daily"])
        period_combo.setFixedHeight(32)
        period_combo.setStyleSheet("""
            QComboBox {
                background: white;
                border: 1.5px solid #dde3e8;
                border-radius: 16px;
                padding: 4px 12px;
                font-size: 12px;
                font-weight: 600;
                color: #2B3A45;
                min-width: 90px;
            }
            QComboBox::drop-down { border: none; width: 20px; }
            QComboBox QAbstractItemView {
                background: white;
                border: 1px solid #dde3e8;
                border-radius: 8px;
                selection-background-color: #2BBFBF;
                selection-color: white;
            }
        """)
        bar_top.addWidget(period_combo)
        bar_lay.addLayout(bar_top)

        # Build bar data from monthly summary
        bar_data = [
            {"month": r.get("month", "")[:3], "rate": r.get("present", 0)}
            for r in self.monthly[-6:]
        ] or [
            {"month": "Jan", "rate": 85},
            {"month": "Feb", "rate": 89},
            {"month": "Mar", "rate": 81},
            {"month": "Apr", "rate": 91},
        ]
        self._bar_chart = _BarChart(bar_data)
        bar_lay.addWidget(self._bar_chart)
        mid_row.addWidget(bar_card, 55)

        # — Donut chart card —
        donut_card, donut_lay = _chart_card()
        donut_card.setFixedHeight(340)
        donut_lay.addWidget(_card_title("Department Distribution"))

        dept_data = self.summary.get("dept_distribution", [
            {"name": "Engineering", "count": 18},
            {"name": "Marketing",   "count": 10},
            {"name": "Finance",     "count": 5},
            {"name": "HR",          "count": 8},
            {"name": "Sales",       "count": 7},
        ])
        donut_lay.addWidget(_DonutChart(dept_data))
        donut_lay.addSpacing(8)

        # Legend (2-column grid)
        legend_widget = QWidget()
        legend_widget.setStyleSheet("background: transparent;")
        legend_grid = QHBoxLayout(legend_widget)
        legend_grid.setContentsMargins(0, 0, 0, 0)
        legend_grid.setSpacing(0)

        col1 = QVBoxLayout()
        col1.setSpacing(6)
        col2 = QVBoxLayout()
        col2.setSpacing(6)

        for i, d in enumerate(dept_data):
            dot = QLabel("●")
            dot.setStyleSheet(
                f"color: {DEPT_COLORS[i % len(DEPT_COLORS)]}; font-size: 14px;"
                "background: transparent;"
            )
            name = QLabel(d["name"])
            name.setStyleSheet(f"color: {TEXT}; font-size: 12px; background: transparent;")
            row = QHBoxLayout()
            row.setSpacing(6)
            row.addWidget(dot)
            row.addWidget(name)
            row.addStretch()
            row_w = QWidget()
            row_w.setStyleSheet("background: transparent;")
            row_w.setLayout(row)
            if i % 2 == 0:
                col1.addWidget(row_w)
            else:
                col2.addWidget(row_w)

        legend_grid.addLayout(col1)
        legend_grid.addLayout(col2)
        donut_lay.addWidget(legend_widget)
        donut_lay.addStretch()
        mid_row.addWidget(donut_card, 45)

        root.addLayout(mid_row)

        # ── 3. Line chart (Weekly Trend) + Export ─────────────────────────────
        line_card, line_lay = _chart_card()
        line_card.setFixedHeight(320)

        line_top = QHBoxLayout()
        line_top.addWidget(_card_title("Weekly Attendance Trend"))
        line_top.addStretch()

        export_btn = QPushButton("⬇  Export Report")
        export_btn.setFixedHeight(38)
        export_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        export_btn.setStyleSheet(f"""
            QPushButton {{
                background: {PRIMARY_HEX};
                color: white;
                border: none;
                border-radius: 19px;
                font-size: 13px;
                font-weight: 700;
                padding: 0 20px;
            }}
            QPushButton:hover {{ background: #0e9f9f; }}
        """)
        export_btn.clicked.connect(self._export_report)
        line_top.addWidget(export_btn)
        line_lay.addLayout(line_top)

        weekly_data = self.summary.get("weekly_trend", [
            {"day": "Mon", "rate": 100},
            {"day": "Tue", "rate": 96},
            {"day": "Wed", "rate": 88},
            {"day": "Thu", "rate": 92},
            {"day": "Fri", "rate": 85},
        ])
        line_lay.addWidget(_LineChart(weekly_data))
        root.addWidget(line_card)

        root.addStretch()

    # ── Export ────────────────────────────────────────────────────────────────
    def _export_report(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Report", "attendance_report.csv",
            "CSV Files (*.csv)"
        )
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["AttendPro — Attendance Report"])
                writer.writerow([f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"])
                writer.writerow([])
                writer.writerow(["Summary"])
                writer.writerow(["Avg Attendance", f"{self.summary.get('avg_attendance', 0)}%"])
                writer.writerow(["Total Employees", self.summary.get("total_employees", 0)])
                writer.writerow(["Avg Hours/Day", f"{self.summary.get('avg_hours', 0)}h"])
                writer.writerow(["Absent Today", self.summary.get("absent_today", 0)])
                writer.writerow([])
                writer.writerow(["Monthly Breakdown"])
                writer.writerow(["Month", "Present", "Late", "Absent"])
                for r in self.monthly:
                    writer.writerow([
                        r.get("month", ""),
                        r.get("present", 0),
                        r.get("late", 0),
                        r.get("absent", 0),
                    ])
            QMessageBox.information(self, "Export Successful",
                                    f"Report saved to:\n{path}")
        except Exception as e:
            QMessageBox.warning(self, "Export Failed", str(e))