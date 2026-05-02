"""
views/dialogs/add_schedule_dialog.py
=====================================
Modal dialog for adding a new schedule.
Matches the AttendPro teal/white card aesthetic.
Part of the View layer in the MVC architecture.
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QComboBox, QCheckBox,
    QFrame, QWidget, QGraphicsDropShadowEffect,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor

from views.design import PRIMARY, PRIMARY_DARK, TEXT, TEXT_MUTED, DANGER


DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

SHIFT_PRESETS = {
    "Morning Shift":   ("08:00", "17:00"),
    "Afternoon Shift": ("14:00", "23:00"),
    "Night Shift":     ("22:00", "06:00"),
    "Flexible":        ("10:00", "19:00"),
    "Custom":          ("", ""),
}

FIELD_STYLE = f"""
    QLineEdit {{
        background: #EFF4F8;
        border: 1.5px solid rgba(43,191,191,0.2);
        border-radius: 10px;
        padding: 10px 14px;
        font-size: 13px;
        color: {TEXT};
    }}
    QLineEdit:focus {{ border-color: {PRIMARY}; }}
"""

COMBO_STYLE = f"""
    QComboBox {{
        background: #EFF4F8;
        border: 1.5px solid rgba(43,191,191,0.2);
        border-radius: 10px;
        padding: 10px 14px;
        font-size: 13px;
        color: {TEXT};
    }}
    QComboBox:focus {{ border-color: {PRIMARY}; }}
    QComboBox::drop-down {{ border: none; width: 26px; }}
    QComboBox QAbstractItemView {{
        background: white;
        border: 1px solid #dde3e8;
        border-radius: 8px;
        selection-background-color: {PRIMARY};
        selection-color: white;
    }}
"""


class AddScheduleDialog(QDialog):
    """
    Modal dialog that collects schedule data and emits schedule_saved.

    Signals
    -------
    schedule_saved(employee_id, shift_type, start_time, end_time, working_days)
    """

    schedule_saved = pyqtSignal(int, str, str, str, str)

    def __init__(self, employees: list[dict], parent=None):
        """
        Args:
            employees: list of dicts with keys 'id', 'name', 'department'
        """
        super().__init__(parent)
        self.employees = employees
        self.setWindowTitle("Add Schedule")
        self.setModal(True)
        self.setFixedWidth(480)
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.FramelessWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._build_ui()

    # ── UI ────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 16, 16, 16)

        card = QFrame()
        card.setStyleSheet(
            "QFrame { background: white; border-radius: 20px; border: none; }"
        )
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(40)
        shadow.setOffset(0, 10)
        shadow.setColor(QColor(43, 100, 130, 60))
        card.setGraphicsEffect(shadow)

        lay = QVBoxLayout(card)
        lay.setContentsMargins(28, 26, 28, 26)
        lay.setSpacing(16)

        # ── Title row ─────────────────────────────────────────────────────────
        title_row = QHBoxLayout()
        icon_lbl = QLabel("🗓")
        icon_lbl.setStyleSheet(
            f"background:{PRIMARY}; border-radius:10px; font-size:18px;"
            "padding:6px 10px;"
        )
        title_lbl = QLabel("Add New Schedule")
        title_lbl.setStyleSheet(
            f"font-size:17px; font-weight:700; color:{TEXT};"
        )
        close_btn = QPushButton("✕")
        close_btn.setFixedSize(30, 30)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet(
            f"QPushButton {{ background: #f0f4f8; border: none; border-radius: 8px;"
            f"color: {TEXT_MUTED}; font-size: 13px; }}"
            "QPushButton:hover { background: #e2e8f0; }"
        )
        close_btn.clicked.connect(self.reject)
        title_row.addWidget(icon_lbl)
        title_row.addSpacing(10)
        title_row.addWidget(title_lbl)
        title_row.addStretch()
        title_row.addWidget(close_btn)
        lay.addLayout(title_row)

        # divider
        div = QFrame()
        div.setFrameShape(QFrame.Shape.HLine)
        div.setStyleSheet("background:#eef2f6; border:none; max-height:1px;")
        lay.addWidget(div)

        # ── Error banner ──────────────────────────────────────────────────────
        self._error_lbl = QLabel("")
        self._error_lbl.setWordWrap(True)
        self._error_lbl.setStyleSheet(
            f"background:rgba(239,68,68,0.1); color:#b91c1c;"
            f"border-left:4px solid {DANGER}; border-radius:8px;"
            "padding:8px 12px; font-size:12px;"
        )
        self._error_lbl.hide()
        lay.addWidget(self._error_lbl)

        # ── Employee picker ───────────────────────────────────────────────────
        lay.addWidget(self._lbl("Employee *"))
        self._emp_combo = QComboBox()
        self._emp_combo.setStyleSheet(COMBO_STYLE)
        self._emp_combo.setFixedHeight(44)
        for emp in self.employees:
            label = f"{emp['name']}  ({emp.get('department', '')})"
            self._emp_combo.addItem(label, userData=emp["id"])
        lay.addWidget(self._emp_combo)

        # ── Shift Type ────────────────────────────────────────────────────────
        lay.addWidget(self._lbl("Shift Type *"))
        self._shift_combo = QComboBox()
        self._shift_combo.setStyleSheet(COMBO_STYLE)
        self._shift_combo.setFixedHeight(44)
        for name in SHIFT_PRESETS:
            self._shift_combo.addItem(name)
        self._shift_combo.currentTextChanged.connect(self._on_shift_changed)
        lay.addWidget(self._shift_combo)

        # ── Time row ──────────────────────────────────────────────────────────
        time_row = QHBoxLayout()
        time_row.setSpacing(12)

        start_col = QVBoxLayout()
        start_col.addWidget(self._lbl("Start Time *"))
        self._start = QLineEdit()
        self._start.setPlaceholderText("08:00")
        self._start.setStyleSheet(FIELD_STYLE)
        self._start.setFixedHeight(44)
        start_col.addWidget(self._start)

        end_col = QVBoxLayout()
        end_col.addWidget(self._lbl("End Time *"))
        self._end = QLineEdit()
        self._end.setPlaceholderText("17:00")
        self._end.setStyleSheet(FIELD_STYLE)
        self._end.setFixedHeight(44)
        end_col.addWidget(self._end)

        time_row.addLayout(start_col)
        time_row.addLayout(end_col)
        lay.addLayout(time_row)

        # pre-fill from default shift
        self._on_shift_changed(self._shift_combo.currentText())

        # ── Working Days ──────────────────────────────────────────────────────
        lay.addWidget(self._lbl("Working Days *"))
        days_wrap = QWidget()
        days_wrap.setStyleSheet("background:transparent;")
        days_row = QHBoxLayout(days_wrap)
        days_row.setContentsMargins(0, 0, 0, 0)
        days_row.setSpacing(6)

        self._day_checks: dict[str, QCheckBox] = {}
        default_days = {"Mon", "Tue", "Wed", "Thu", "Fri"}
        for day in DAYS:
            cb = QCheckBox(day)
            cb.setChecked(day in default_days)
            cb.setStyleSheet(f"""
                QCheckBox {{
                    font-size: 12px;
                    font-weight: 600;
                    color: {TEXT};
                    spacing: 4px;
                }}
                QCheckBox::indicator {{
                    width: 16px; height: 16px;
                    border-radius: 4px;
                    border: 1.5px solid #c8d4de;
                    background: #f0f4f8;
                }}
                QCheckBox::indicator:checked {{
                    background: {PRIMARY};
                    border-color: {PRIMARY};
                    image: none;
                }}
            """)
            self._day_checks[day] = cb
            days_row.addWidget(cb)
        days_row.addStretch()
        lay.addWidget(days_wrap)

        # ── Action buttons ────────────────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setFixedHeight(44)
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.setStyleSheet(f"""
            QPushButton {{
                background: #f0f4f8; color: {TEXT_MUTED};
                border: none; border-radius: 10px;
                font-size: 13px; font-weight: 600;
                padding: 0 20px;
            }}
            QPushButton:hover {{ background: #e2e8f0; }}
        """)
        cancel_btn.clicked.connect(self.reject)

        save_btn = QPushButton("＋  Save Schedule")
        save_btn.setFixedHeight(44)
        save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_btn.setStyleSheet(f"""
            QPushButton {{
                background: {PRIMARY}; color: white;
                border: none; border-radius: 10px;
                font-size: 13px; font-weight: 700;
                padding: 0 24px;
            }}
            QPushButton:hover {{ background: {PRIMARY_DARK}; }}
        """)
        save_btn.clicked.connect(self._on_save)

        btn_row.addWidget(cancel_btn)
        btn_row.addStretch()
        btn_row.addWidget(save_btn)
        lay.addLayout(btn_row)

        outer.addWidget(card)

    # ── Helpers ───────────────────────────────────────────────────────────────
    def _lbl(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet(
            f"font-size:12px; font-weight:600; color:{TEXT_MUTED};"
            "margin-bottom:2px;"
        )
        return lbl

    def _on_shift_changed(self, shift_name: str):
        start, end = SHIFT_PRESETS.get(shift_name, ("", ""))
        if start:
            self._start.setText(start)
        if end:
            self._end.setText(end)
        editable = (shift_name == "Custom")
        self._start.setReadOnly(not editable)
        self._end.setReadOnly(not editable)

    def _show_error(self, msg: str):
        self._error_lbl.setText(msg)
        self._error_lbl.show()

    def _clear_error(self):
        self._error_lbl.hide()
        self._error_lbl.setText("")

    # ── Slot ──────────────────────────────────────────────────────────────────
    def _on_save(self):
        self._clear_error()

        emp_id     = self._emp_combo.currentData()
        shift_type = self._shift_combo.currentText()
        start      = self._start.text().strip()
        end        = self._end.text().strip()
        days       = [d for d, cb in self._day_checks.items() if cb.isChecked()]

        if not emp_id:
            self._show_error("Please select an employee.")
            return
        if not start or not end:
            self._show_error("Please enter start and end times.")
            return
        if not days:
            self._show_error("Please select at least one working day.")
            return

        working_days_str = ",".join(days)
        self.schedule_saved.emit(emp_id, shift_type, start, end, working_days_str)
        self.accept()