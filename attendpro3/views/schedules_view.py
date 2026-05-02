"""
views/schedules_view.py
========================
Schedules page — lists employee shift schedules.
Part of the View layer in the MVC architecture.
"""

from PyQt6.QtWidgets import (
    QScrollArea, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QFrame, QPushButton, QSizePolicy, QMessageBox,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui  import QColor

from views.design  import PRIMARY, TEXT, TEXT_MUTED
from views.dialogs.add_schedule_dialog import AddScheduleDialog


# ── tiny helpers ──────────────────────────────────────────────────────────────

def _stat_card(title: str, value: str, accent: bool = False) -> QFrame:
    card = QFrame()
    card.setStyleSheet(
        "QFrame { background:rgba(255,255,255,200); border-radius:14px; border:none; }"
    )
    card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    card.setFixedHeight(110)

    lay = QVBoxLayout(card)
    lay.setContentsMargins(22, 18, 22, 18)
    lay.setSpacing(6)

    title_lbl = QLabel(title)
    title_lbl.setStyleSheet(
        f"color:{TEXT_MUTED};font-size:13px;font-weight:500;background:transparent;"
    )
    val_color = "#f59e0b" if accent else PRIMARY
    val_lbl = QLabel(value)
    val_lbl.setStyleSheet(
        f"color:{val_color};font-size:28px;font-weight:700;background:transparent;"
    )
    lay.addWidget(title_lbl)
    lay.addWidget(val_lbl)
    return card


def _shift_badge(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lbl.setStyleSheet(
        "background:#e8edf2; border-radius:8px;"
        f"color:{TEXT}; font-size:12px; font-weight:600; padding:4px 14px;"
    )
    lbl.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
    return lbl


def _day_pill(day: str) -> QLabel:
    lbl = QLabel(day)
    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lbl.setFixedSize(38, 26)
    lbl.setStyleSheet(
        f"background:transparent; border:1.5px solid {PRIMARY}; border-radius:6px;"
        f"color:{PRIMARY}; font-size:11px; font-weight:600;"
    )
    return lbl


def _icon_btn(emoji: str, danger: bool = False) -> QPushButton:
    color = "#ef4444" if danger else TEXT_MUTED
    btn = QPushButton(emoji)
    btn.setFixedSize(32, 32)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setStyleSheet(
        f"QPushButton{{background:transparent;border:none;font-size:15px;color:{color};}}"
        f"QPushButton:hover{{background:rgba(0,0,0,0.06);border-radius:6px;}}"
    )
    return btn


# ── Main view ─────────────────────────────────────────────────────────────────

class SchedulesView(QScrollArea):
    """
    Schedules page.

    Signals
    -------
    add_requested           – emitted when "+ Add Schedule" is clicked
    edit_requested(int)     – emitted with schedule id when ✏ is clicked
    delete_requested(int)   – emitted with schedule id when 🗑 is clicked
    schedule_saved(...)     – forwarded from the dialog on confirmed save
    """

    add_requested    = pyqtSignal()
    edit_requested   = pyqtSignal(int)
    delete_requested = pyqtSignal(int)
    # (employee_id, shift_type, start_time, end_time, working_days)
    schedule_saved   = pyqtSignal(int, str, str, str, str)

    def __init__(self, schedules: list[dict], employees: list[dict] = None):
        super().__init__()
        self.schedules = schedules
        self.employees = employees or []
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._build()

    # ── public refresh ────────────────────────────────────────────────────────
    def refresh(self, schedules: list[dict], employees: list[dict] = None):
        self.schedules = schedules
        if employees is not None:
            self.employees = employees
        old = self.widget()
        if old:
            old.deleteLater()
        self._build()

    # ── build ─────────────────────────────────────────────────────────────────
    def _build(self):
        container = QWidget()
        container.setStyleSheet("background:transparent;")
        self.setWidget(container)

        root = QVBoxLayout(container)
        root.setContentsMargins(0, 0, 0, 32)
        root.setSpacing(0)

        # Stat cards
        total    = len(self.schedules)
        active   = sum(1 for s in self.schedules if s.get("is_active_today", True))
        n_shifts = len({s.get("shift_type", "") for s in self.schedules if s.get("shift_type")})

        stats_row = QHBoxLayout()
        stats_row.setSpacing(18)
        stats_row.addWidget(_stat_card("Total Schedules", str(total)))
        stats_row.addWidget(_stat_card("Active Today",    str(active)))
        stats_row.addWidget(_stat_card("Shifts",          str(n_shifts), accent=True))
        root.addLayout(stats_row)
        root.addSpacing(20)

        # "+ Add Schedule" button
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        add_btn = QPushButton("＋  Add Schedule")
        add_btn.setFixedHeight(44)
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.setStyleSheet(
            f"QPushButton {{ background:{PRIMARY}; color:white; font-size:13px;"
            f"font-weight:700; border:none; border-radius:10px; padding:0 24px; }}"
            "QPushButton:hover { background:#0e9f9f; }"
        )
        add_btn.clicked.connect(self._open_add_dialog)
        btn_row.addWidget(add_btn)
        root.addLayout(btn_row)
        root.addSpacing(18)

        # Schedule cards
        if self.schedules:
            for s in self.schedules:
                root.addWidget(self._make_schedule_card(s))
                root.addSpacing(12)
        else:
            empty = QLabel("No schedules found.")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet(
                f"color:{TEXT_MUTED};font-size:14px;padding:60px;background:transparent;"
            )
            root.addWidget(empty)

        root.addStretch()

    # ── open dialog ───────────────────────────────────────────────────────────
    def _open_add_dialog(self):
        if not self.employees:
            QMessageBox.warning(
                self, "No Employees",
                "No employees found. Please add employees first."
            )
            return

        dlg = AddScheduleDialog(self.employees, parent=self)
        dlg.schedule_saved.connect(self._on_dialog_saved)
        dlg.exec()

    def _on_dialog_saved(
        self,
        employee_id: int,
        shift_type: str,
        start_time: str,
        end_time: str,
        working_days: str,
    ):
        """Forward the dialog's signal up to the controller layer."""
        self.schedule_saved.emit(
            employee_id, shift_type, start_time, end_time, working_days
        )

    # ── individual schedule card ──────────────────────────────────────────────
    def _make_schedule_card(self, s: dict) -> QFrame:
        card = QFrame()
        card.setStyleSheet(
            "QFrame { background:rgba(255,255,255,200); border-radius:14px; border:none; }"
        )

        outer = QVBoxLayout(card)
        outer.setContentsMargins(22, 18, 22, 18)
        outer.setSpacing(14)

        # Header
        hdr = QHBoxLayout()
        hdr.setSpacing(12)

        av = QLabel("🗓")
        av.setFixedSize(44, 44)
        av.setAlignment(Qt.AlignmentFlag.AlignCenter)
        av.setStyleSheet(
            f"background:{PRIMARY}; border-radius:22px; font-size:20px; color:white;"
        )
        hdr.addWidget(av)

        info_col = QVBoxLayout()
        info_col.setSpacing(2)
        nm = QLabel(s.get("name", ""))
        nm.setStyleSheet(f"color:{TEXT};font-size:15px;font-weight:700;background:transparent;")
        dept = QLabel(s.get("department", "") or "")
        dept.setStyleSheet(f"color:{TEXT_MUTED};font-size:12px;background:transparent;")
        info_col.addWidget(nm)
        info_col.addWidget(dept)
        hdr.addLayout(info_col)
        hdr.addStretch()

        sid = s.get("id", 0)
        edit_btn = _icon_btn("✏")
        edit_btn.clicked.connect(lambda _, i=sid: self.edit_requested.emit(i))
        del_btn  = _icon_btn("🗑", danger=True)
        del_btn.clicked.connect(lambda _, i=sid: self.delete_requested.emit(i))
        hdr.addWidget(edit_btn)
        hdr.addWidget(del_btn)
        outer.addLayout(hdr)

        # Meta row
        meta = QHBoxLayout()
        meta.setSpacing(0)

        shift_col = QVBoxLayout()
        shift_col.setSpacing(6)
        shift_col.addWidget(
            self._meta_label("Shift Type")
        )
        shift_col.addWidget(_shift_badge(s.get("shift_type", "—")))
        meta.addLayout(shift_col)
        meta.addStretch()

        time_col = QVBoxLayout()
        time_col.setSpacing(6)
        time_col.addWidget(self._meta_label("Time"))
        time_val_row = QHBoxLayout()
        time_val_row.setSpacing(5)
        clock_lbl = QLabel("🕐")
        clock_lbl.setStyleSheet("font-size:13px;background:transparent;")
        range_lbl = QLabel(f"{s.get('start_time','—')} - {s.get('end_time','—')}")
        range_lbl.setStyleSheet(
            f"color:{TEXT};font-size:13px;font-weight:600;background:transparent;"
        )
        time_val_row.addWidget(clock_lbl)
        time_val_row.addWidget(range_lbl)
        time_val_row.addStretch()
        time_col.addLayout(time_val_row)
        meta.addLayout(time_col)
        meta.addStretch()

        days_col = QVBoxLayout()
        days_col.setSpacing(6)
        days_col.addWidget(self._meta_label("Working Days"))
        raw_days = s.get("working_days", "")
        day_list = [d.strip() for d in raw_days.split(",") if d.strip()] if raw_days else []
        pills_row = QHBoxLayout()
        pills_row.setSpacing(4)
        for day in day_list:
            pills_row.addWidget(_day_pill(day[:3]))
        pills_row.addStretch()
        days_col.addLayout(pills_row)
        meta.addLayout(days_col)

        outer.addLayout(meta)
        return card

    def _meta_label(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet(
            f"color:{TEXT_MUTED};font-size:12px;font-weight:600;background:transparent;"
        )
        return lbl