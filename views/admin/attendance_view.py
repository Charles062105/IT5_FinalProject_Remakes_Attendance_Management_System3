"""
views/admin/attendance_view.py
================================
Attendance page — employee self-service clock panel + admin log table.
Part of the View layer in the MVC architecture.
"""

from datetime import datetime
from PyQt6.QtWidgets import (
    QScrollArea, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QSizePolicy,
    QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QDateEdit, QComboBox,
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QDate
from PyQt6.QtGui import QColor


# ── Colour tokens ─────────────────────────────────────────────────────────────
TEAL         = "#1B9E8A"
TEAL_LIGHT   = "#E1F5EE"
TEAL_DARK    = "#0F6E56"
AMBER        = "#E6A028"
AMBER_LIGHT  = "#FDF3E0"
AMBER_DARK   = "#854F0B"
RED          = "#E05A5A"
RED_LIGHT    = "#FDE8E8"
RED_DARK     = "#C0392B"
PURPLE       = "#7C3AED"
PURPLE_LIGHT = "#F5F3FF"
PURPLE_DARK  = "#5B21B6"
CARD_BG      = "#FFFFFF"
MUTED        = "#8FAFC4"
DARK         = "#1A2A38"
TEXT_COL     = "#2A3F52"
BORDER       = "#DBE8F0"
ROW_ALT      = "#F7FAFC"
HDR_TEXT     = "#6B8FA8"


# ── Shared helpers ────────────────────────────────────────────────────────────

def _card() -> QFrame:
    f = QFrame()
    f.setStyleSheet(
        f"QFrame{{background:{CARD_BG};border-radius:16px;border:1px solid #E8F0F5;}}"
    )
    return f


def _badge(parent, status: str) -> QLabel:
    colours = {
        "Present": (TEAL_LIGHT,  TEAL_DARK),
        "Late":    (AMBER_LIGHT, AMBER_DARK),
        "Absent":  (RED_LIGHT,   RED_DARK),
    }
    bg, fg = colours.get(status, ("#F0F4F8", MUTED))
    lbl = QLabel(status, parent)
    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lbl.setFixedHeight(26)
    lbl.setStyleSheet(
        f"background:{bg};color:{fg};"
        "border-radius:13px;font-size:11px;font-weight:700;"
        "border:none;padding:0 14px;"
    )
    return lbl


def _action_btn(parent, label, icon, bg, bg_light, bg_dark) -> QPushButton:
    btn = QPushButton(f"{icon}  {label}", parent)
    btn.setFixedHeight(30)
    btn.setMinimumWidth(10)
    btn.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setStyleSheet(
        f"QPushButton{{"
        f"  background:{bg_light};color:{bg_dark};"
        f"  border:1.5px solid {bg};border-radius:15px;"
        f"  padding:0 14px;font-size:12px;font-weight:700;"
        f"}}"
        f"QPushButton:hover{{background:{bg};color:white;}}"
        f"QPushButton:pressed{{background:{bg_dark};color:white;}}"
        f"QPushButton:disabled{{background:#F0F4F8;color:#AABFCC;border:1.5px solid #D8E5EE;}}"
    )
    return btn


def _mark_present_btn(parent=None) -> QPushButton:
    return _action_btn(parent, "Mark Present", "●", TEAL,   TEAL_LIGHT,   TEAL_DARK)


def _mark_absent_btn(parent=None) -> QPushButton:
    return _action_btn(parent, "Mark Absent",  "●", RED,    RED_LIGHT,    RED_DARK)


def _checkout_btn(parent=None) -> QPushButton:
    return _action_btn(parent, "Check Out",    "◷", PURPLE, PURPLE_LIGHT, PURPLE_DARK)


def _checked_out_label(parent=None) -> QLabel:
    lbl = QLabel("✔  Checked Out", parent)
    lbl.setFixedHeight(30)
    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lbl.setStyleSheet(
        f"color:{MUTED};font-size:11px;font-weight:600;"
        f"background:#F4F8FB;border-radius:15px;"
        f"border:1.5px solid {BORDER};padding:0 12px;"
    )
    return lbl


def _cell_wrap(widget: QWidget,
               align=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
               ) -> QWidget:
    wrap = QWidget()
    lay  = QHBoxLayout(wrap)
    lay.setContentsMargins(6, 0, 6, 0)
    lay.setSpacing(0)
    lay.setAlignment(align)
    widget.setParent(wrap)
    lay.addWidget(widget)
    return wrap


def _pill_ctrl(widget: QWidget) -> QFrame:
    frame = QFrame()
    frame.setStyleSheet(
        f"QFrame{{background:{CARD_BG};border-radius:17px;border:1px solid {BORDER};}}"
    )
    lay = QHBoxLayout(frame)
    lay.setContentsMargins(10, 0, 10, 0)
    lay.setSpacing(0)
    widget.setParent(frame)
    lay.addWidget(widget)
    return frame


# ── Mini stat card ────────────────────────────────────────────────────────────

class _StatCard(QFrame):
    def __init__(self, label: str, value: int, accent: str, fill_pct: int = 0):
        super().__init__()
        self._accent        = accent
        self._fill_pct      = max(0, min(fill_pct, 100))
        self._bar_fill      = None
        self._bar_container = None

        self.setStyleSheet(
            f"QFrame{{background:{CARD_BG};border-radius:16px;border:1px solid #E8F0F5;}}"
        )
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumHeight(110)
        self._build(label, value)

    def _build(self, label: str, value: int):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(22, 16, 22, 0)
        outer.setSpacing(0)

        top = QHBoxLayout()
        lbl = QLabel(label)
        lbl.setStyleSheet(
            f"color:{HDR_TEXT};font-size:13px;font-weight:500;"
            "background:transparent;border:none;"
        )
        top.addWidget(lbl)
        top.addStretch()

        r = int(self._accent[1:3], 16)
        g = int(self._accent[3:5], 16)
        b = int(self._accent[5:7], 16)
        dot_outer = QLabel()
        dot_outer.setFixedSize(32, 32)
        dot_outer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dot_outer.setStyleSheet(
            f"background:rgba({r},{g},{b},30);border-radius:16px;border:none;"
        )
        dot = QLabel(dot_outer)
        dot.setFixedSize(11, 11)
        dot.move(10, 10)
        dot.setStyleSheet(
            f"background:{self._accent};border-radius:5px;border:none;"
        )
        top.addWidget(dot_outer)
        outer.addLayout(top)

        val_lbl = QLabel(str(value))
        val_lbl.setStyleSheet(
            f"color:{self._accent};font-size:28px;font-weight:700;"
            "background:transparent;border:none;"
        )
        outer.addWidget(val_lbl)
        outer.addSpacing(8)

        bar_container = QFrame()
        bar_container.setFixedHeight(4)
        bar_container.setStyleSheet(
            "QFrame{background:#E8F0F5;border-radius:2px;border:none;}"
        )
        outer.addWidget(bar_container)
        outer.addSpacing(14)
        self._bar_container = bar_container

        if self._fill_pct > 0:
            fill = QFrame(bar_container)
            fill.setFixedHeight(4)
            fill.setStyleSheet(
                f"QFrame{{background:{self._accent};border-radius:2px;border:none;}}"
            )
            self._bar_fill = fill

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._bar_fill and self._bar_container:
            w = self._bar_container.width()
            self._bar_fill.setFixedWidth(max(1, int(w * self._fill_pct / 100)))


# ── AttendanceView ────────────────────────────────────────────────────────────

class AttendanceView(QScrollArea):
    """
    Attendance page view.

    Signals:
        time_in_requested()         — employee clicks Time In
        time_out_requested()        — employee clicks Time Out
        mark_present_requested(int) — admin marks employee present (emp_id)
        mark_absent_requested(int)  — admin marks employee absent  (emp_id)
        checkout_requested(int)     — admin checks out employee    (emp_id)
    """

    time_in_requested      = pyqtSignal()
    time_out_requested     = pyqtSignal()
    mark_present_requested = pyqtSignal(int)
    mark_absent_requested  = pyqtSignal(int)
    checkout_requested     = pyqtSignal(int)

    def __init__(self, user_role: str, employee: dict | None,
                 history: list[dict], admin_log: list[dict]):
        super().__init__()
        self.user_role = user_role
        self.employee  = employee
        self.history   = history
        self.admin_log = admin_log

        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setStyleSheet("background:transparent;")
        self._build()

    # ── Top-level layout ──────────────────────────────────────────────────────

    def _build(self):
        container = QWidget()
        container.setStyleSheet("background:transparent;")
        self.setWidget(container)
        lay = QVBoxLayout(container)
        lay.setContentsMargins(0, 0, 0, 32)
        lay.setSpacing(18)

        if self.user_role == "employee" and self.employee:
            lay.addWidget(self._build_stat_row_employee())
            lay.addWidget(self._build_clock_card())
            lay.addWidget(self._build_history_card())
        else:
            lay.addWidget(self._build_stat_row_admin())
            lay.addWidget(self._build_admin_log_card())

        lay.addStretch()

    # ── Stat rows ─────────────────────────────────────────────────────────────

    def _build_stat_row_employee(self) -> QWidget:
        total   = len(self.history)
        present = sum(1 for r in self.history if r.get("status") in ("Present", "Late"))
        late    = sum(1 for r in self.history if r.get("status") == "Late")
        absent  = total - present

        row = QWidget()
        row.setStyleSheet("background:transparent;")
        lay = QHBoxLayout(row)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(16)
        lay.addWidget(_StatCard("Days Present", present, TEAL,
                                int(present / max(total, 1) * 100)))
        lay.addWidget(_StatCard("Days Late",    late,    AMBER,
                                int(late    / max(total, 1) * 100)))
        lay.addWidget(_StatCard("Days Absent",  absent,  RED,
                                int(absent  / max(total, 1) * 100)))
        return row

    def _build_stat_row_admin(self) -> QWidget:
        present = sum(1 for r in self.admin_log if r.get("status") in ("Present", "Late"))
        late    = sum(1 for r in self.admin_log if r.get("status") == "Late")
        absent  = sum(1 for r in self.admin_log
                      if r.get("status") == "Absent" or not r.get("status"))
        total   = max(present + absent, 1)

        row = QWidget()
        row.setStyleSheet("background:transparent;")
        lay = QHBoxLayout(row)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(16)
        lay.addWidget(_StatCard("Present Today", present, TEAL,
                                int(present / total * 100)))
        lay.addWidget(_StatCard("Late Today",    late,    AMBER,
                                int(late    / total * 100)))
        lay.addWidget(_StatCard("Absent Today",  absent,  RED,
                                int(absent  / total * 100)))
        return row

    # ── Employee clock card ───────────────────────────────────────────────────

    def _build_clock_card(self) -> QFrame:
        card = _card()
        lay  = QVBoxLayout(card)
        lay.setContentsMargins(28, 28, 28, 28)
        lay.setSpacing(0)

        hdr = QHBoxLayout()
        title = QLabel("Time & Attendance")
        title.setStyleSheet(
            f"color:{DARK};font-size:16px;font-weight:700;"
            "background:transparent;border:none;"
        )
        hdr.addWidget(title)
        hdr.addStretch()

        today_rec = next(
            (r for r in self.history
             if r.get("date") == datetime.now().strftime("%Y-%m-%d")), None
        )
        today_status = today_rec.get("status", "Absent") if today_rec else "Absent"
        chip = _badge(None, today_status)
        chip.setText(today_status)
        hdr.addWidget(chip)
        lay.addLayout(hdr)
        lay.addSpacing(24)

        self._clock_lbl = QLabel("00:00:00")
        self._clock_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._clock_lbl.setStyleSheet(
            f"color:{TEAL};font-size:48px;font-weight:700;"
            "background:transparent;border:none;letter-spacing:2px;"
        )
        lay.addWidget(self._clock_lbl)

        self._date_lbl = QLabel("")
        self._date_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._date_lbl.setStyleSheet(
            f"color:{MUTED};font-size:13px;background:transparent;border:none;"
        )
        lay.addWidget(self._date_lbl)
        lay.addSpacing(8)

        times_row = QHBoxLayout()
        times_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        times_row.setSpacing(40)

        def _time_block(label: str, value: str) -> QWidget:
            w  = QWidget()
            w.setStyleSheet("background:transparent;")
            wl = QVBoxLayout(w)
            wl.setContentsMargins(0, 0, 0, 0)
            wl.setSpacing(2)
            wl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl = QLabel(label)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet(
                f"color:{MUTED};font-size:11px;font-weight:600;"
                "background:transparent;border:none;"
            )
            val = QLabel(value or "—")
            val.setAlignment(Qt.AlignmentFlag.AlignCenter)
            val.setStyleSheet(
                f"color:{TEXT_COL};font-size:20px;font-weight:700;"
                "background:transparent;border:none;"
            )
            wl.addWidget(lbl)
            wl.addWidget(val)
            return w

        time_in_val  = (today_rec.get("time_in",  "") or "—") if today_rec else "—"
        time_out_val = (today_rec.get("time_out", "") or "—") if today_rec else "—"
        hours_val    = str(today_rec.get("hours", "—") or "—") if today_rec else "—"

        div_style = f"color:{BORDER};font-size:24px;background:transparent;border:none;"
        times_row.addWidget(_time_block("Check In",  time_in_val))
        d1 = QLabel("|"); d1.setStyleSheet(div_style)
        times_row.addWidget(d1)
        times_row.addWidget(_time_block("Check Out", time_out_val))
        d2 = QLabel("|"); d2.setStyleSheet(div_style)
        times_row.addWidget(d2)
        times_row.addWidget(_time_block("Hours",     hours_val))
        lay.addLayout(times_row)
        lay.addSpacing(24)

        btn_row = QHBoxLayout()
        btn_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        btn_row.setSpacing(12)

        ti_btn = QPushButton("⏰   Time In")
        ti_btn.setFixedHeight(42)
        ti_btn.setMinimumWidth(140)
        ti_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        ti_btn.setStyleSheet(
            f"QPushButton{{background:{TEAL};color:white;border:none;"
            "border-radius:21px;padding:0 28px;font-weight:700;font-size:14px;}}"
            f"QPushButton:hover{{background:{TEAL_DARK};}}"
        )
        ti_btn.clicked.connect(self.time_in_requested.emit)
        btn_row.addWidget(ti_btn)

        to_btn = QPushButton("🚪   Time Out")
        to_btn.setFixedHeight(42)
        to_btn.setMinimumWidth(140)
        to_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        to_btn.setStyleSheet(
            f"QPushButton{{background:{TEAL_LIGHT};color:{TEAL_DARK};"
            f"border:1.5px solid {TEAL};"
            "border-radius:21px;padding:0 28px;font-weight:700;font-size:14px;}}"
            f"QPushButton:hover{{background:{TEAL};color:white;}}"
        )
        to_btn.clicked.connect(self.time_out_requested.emit)
        btn_row.addWidget(to_btn)

        lay.addLayout(btn_row)

        self._tick()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(1000)

        return card

    def _tick(self):
        now = datetime.now()
        self._clock_lbl.setText(now.strftime("%H:%M:%S"))
        self._date_lbl.setText(now.strftime("%A, %B %d  %Y"))

    # ── Employee history card ─────────────────────────────────────────────────

    def _build_history_card(self) -> QFrame:
        card = _card()
        lay  = QVBoxLayout(card)
        lay.setContentsMargins(22, 20, 22, 20)
        lay.setSpacing(14)

        hdr = QHBoxLayout()
        title = QLabel("My Attendance History")
        title.setStyleSheet(
            f"color:{DARK};font-size:16px;font-weight:700;"
            "background:transparent;border:none;"
        )
        hdr.addWidget(title)
        hdr.addStretch()

        total   = len(self.history)
        present = sum(1 for r in self.history if r.get("status") in ("Present", "Late"))
        chip = QLabel(f"{present}/{total} days present")
        chip.setFixedHeight(28)
        chip.setStyleSheet(
            f"background:{TEAL_LIGHT};color:{TEAL_DARK};"
            "border-radius:14px;font-size:12px;font-weight:600;"
            "border:none;padding:0 14px;"
        )
        hdr.addWidget(chip)
        lay.addLayout(hdr)
        lay.addWidget(self._build_history_table())
        return card

    def _build_history_table(self) -> QTableWidget:
        headers = ["Date", "Check In", "Check Out", "Hours", "Status"]
        table   = self._make_base_table(len(self.history), headers)

        hh = table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for c, w in {1: 90, 2: 90, 3: 70, 4: 100}.items():
            hh.setSectionResizeMode(c, QHeaderView.ResizeMode.Fixed)
            table.setColumnWidth(c, w)

        for i, r in enumerate(self.history):
            table.setItem(i, 0, self._item(r.get("date", "") or ""))
            table.setItem(i, 1, self._item(r.get("time_in",  "") or "—",
                                           muted=not r.get("time_in")))
            table.setItem(i, 2, self._item(r.get("time_out", "") or "—",
                                           muted=not r.get("time_out")))
            table.setItem(i, 3, self._item(str(r.get("hours", "") or "—"),
                                           muted=not r.get("hours")))
            s = r.get("status") or "Absent"
            table.setCellWidget(i, 4,
                _cell_wrap(_badge(None, s),
                           Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter))

        row_h, hdr_h = 52, 44
        table.setFixedHeight(min(480, hdr_h + len(self.history) * row_h + 4))
        return table

    # ── Admin log card ────────────────────────────────────────────────────────

    def _build_admin_log_card(self) -> QFrame:
        card = _card()
        lay  = QVBoxLayout(card)
        lay.setContentsMargins(22, 20, 22, 20)
        lay.setSpacing(14)
        lay.addLayout(self._build_admin_toolbar())
        lay.addWidget(self._build_admin_table())
        return card

    def _build_admin_toolbar(self) -> QHBoxLayout:
        hdr = QHBoxLayout()
        hdr.setSpacing(8)

        title = QLabel("Attendance Log — Today")
        title.setStyleSheet(
            f"color:{DARK};font-size:16px;font-weight:700;"
            "background:transparent;border:none;"
        )
        hdr.addWidget(title)
        hdr.addStretch()

        date_edit = QDateEdit(QDate.currentDate())
        date_edit.setCalendarPopup(True)
        date_edit.setFixedHeight(34)
        date_edit.setStyleSheet(
            f"QDateEdit{{background:transparent;border:none;"
            f"color:{TEXT_COL};font-size:13px;padding:0 4px;}}"
            "QDateEdit::drop-down{border:none;width:18px;}"
        )
        hdr.addWidget(_pill_ctrl(date_edit))

        dept_cb = QComboBox()
        dept_cb.addItems(["All", "Engineering", "HR", "Marketing", "Sales", "Finance"])
        dept_cb.setFixedHeight(34)
        dept_cb.setStyleSheet(
            f"QComboBox{{background:transparent;border:none;"
            f"color:{TEXT_COL};font-size:13px;padding:0 4px;}}"
            "QComboBox::drop-down{border:none;width:18px;}"
            f"QComboBox QAbstractItemView{{background:{CARD_BG};"
            f"border:1px solid {BORDER};border-radius:8px;"
            f"color:{TEXT_COL};selection-background-color:{TEAL_LIGHT};}}"
        )
        hdr.addWidget(_pill_ctrl(dept_cb))

        refresh_btn = QPushButton("↻  Refresh")
        refresh_btn.setFixedHeight(34)
        refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_btn.setStyleSheet(
            f"QPushButton{{background:{CARD_BG};color:{TEXT_COL};"
            f"border:1px solid {BORDER};border-radius:17px;"
            "padding:0 16px;font-size:13px;font-weight:500;}}"
            f"QPushButton:hover{{background:{ROW_ALT};}}"
        )
        refresh_btn.clicked.connect(self._refresh_log)
        hdr.addWidget(refresh_btn)

        exp_btn = QPushButton("↓  Export")
        exp_btn.setFixedHeight(34)
        exp_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        exp_btn.setStyleSheet(
            f"QPushButton{{background:{TEAL};color:white;"
            "border:none;border-radius:17px;"
            "padding:0 18px;font-size:13px;font-weight:700;}}"
            f"QPushButton:hover{{background:{TEAL_DARK};}}"
        )
        hdr.addWidget(exp_btn)
        return hdr

    def _build_admin_table(self) -> QTableWidget:
        headers = ["Employee", "Department", "Check In", "Check Out",
                   "Hours", "Status", "Attendance", "Shift"]
        table   = self._make_base_table(len(self.admin_log), headers)

        hh = table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for c, w in {1: 120, 2: 90, 3: 90, 4: 65, 5: 100, 6: 145, 7: 140}.items():
            hh.setSectionResizeMode(c, QHeaderView.ResizeMode.Fixed)
            table.setColumnWidth(c, w)

        for i, r in enumerate(self.admin_log):
            table.setItem(i, 0, self._item(r.get("name", "")))
            table.setItem(i, 1, self._item(r.get("department", "") or "", muted=True))
            time_in  = r.get("time_in",  "") or "—"
            time_out = r.get("time_out", "") or "—"
            hours    = str(r.get("hours", "") or "—")
            table.setItem(i, 2, self._item(time_in,  muted=(time_in  == "—")))
            table.setItem(i, 3, self._item(time_out, muted=(time_out == "—")))
            table.setItem(i, 4, self._item(hours,    muted=(hours    == "—")))

            status = r.get("status") or "Absent"
            table.setCellWidget(i, 5,
                _cell_wrap(_badge(None, status),
                           Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter))

            eid = r.get("employee_id")

            # Col 6 — Mark Present / Mark Absent toggle
            if status in ("Present", "Late"):
                tog = _mark_absent_btn()
                tog.setToolTip("Mark as Absent today")
                tog.clicked.connect(lambda _, e=eid: self._on_mark_absent(e))
            else:
                tog = _mark_present_btn()
                tog.setToolTip("Mark as Present today")
                tog.clicked.connect(lambda _, e=eid: self._on_mark_present(e))
            table.setCellWidget(i, 6,
                _cell_wrap(tog,
                           Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter))

            # Col 7 — Check Out / Checked Out
            has_in  = bool(r.get("time_in"))
            has_out = bool(r.get("time_out"))
            if has_in and not has_out:
                cobtn = _checkout_btn()
                cobtn.setToolTip("Record Check Out for this employee")
                cobtn.clicked.connect(lambda _, e=eid: self._on_checkout(e))
                table.setCellWidget(i, 7,
                    _cell_wrap(cobtn,
                               Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter))
            elif has_out:
                table.setCellWidget(i, 7,
                    _cell_wrap(_checked_out_label(),
                               Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter))

        row_h, hdr_h = 52, 44
        table.setFixedHeight(min(520, hdr_h + len(self.admin_log) * row_h + 4))
        return table

    # ── Shared table factory ──────────────────────────────────────────────────

    def _make_base_table(self, rows: int, headers: list[str]) -> QTableWidget:
        table = QTableWidget(rows, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.verticalHeader().setVisible(False)
        table.setShowGrid(False)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        table.setAlternatingRowColors(False)
        table.verticalHeader().setDefaultSectionSize(52)
        table.setStyleSheet(f"""
            QTableWidget {{
                background: transparent;
                border: none;
                font-size: 13px;
                color: {TEXT_COL};
            }}
            QHeaderView::section {{
                background: transparent;
                color: {HDR_TEXT};
                font-size: 11px;
                font-weight: 700;
                text-transform: uppercase;
                letter-spacing: 0.5px;
                border: none;
                border-bottom: 2px solid {BORDER};
                padding: 10px 8px;
            }}
            QTableWidget::item {{
                border-bottom: 1px solid #EDF2F7;
                padding: 8px 8px;
            }}
            QTableWidget::item:selected {{
                background: transparent;
            }}
        """)
        return table

    @staticmethod
    def _item(text: str, muted: bool = False) -> QTableWidgetItem:
        it = QTableWidgetItem(str(text))
        it.setForeground(QColor(MUTED if muted else TEXT_COL))
        return it

    # ── Action handlers ───────────────────────────────────────────────────────

    def _on_mark_present(self, emp_id: int) -> None:
        self.mark_present_requested.emit(emp_id)
        QTimer.singleShot(0, self._refresh_log)

    def _on_mark_absent(self, emp_id: int) -> None:
        self.mark_absent_requested.emit(emp_id)
        QTimer.singleShot(0, self._refresh_log)

    def _on_checkout(self, emp_id: int) -> None:
        self.checkout_requested.emit(emp_id)
        QTimer.singleShot(0, self._refresh_log)

    def _refresh_log(self) -> None:
        """Reload data from DB and rebuild the entire view."""
        from controllers.attendance_controller import AttendanceController
        self.admin_log = AttendanceController.get_admin_log()
        self._build()

    def reload(self, admin_log: list[dict]) -> None:
        """Called externally to push fresh data into the view."""
        self.admin_log = admin_log
        self._build()