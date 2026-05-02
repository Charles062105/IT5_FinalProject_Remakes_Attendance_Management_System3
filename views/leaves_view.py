"""
views/leaves_view.py
=====================
Leave Requests page — redesigned to match reference screenshots.
Cards with teal avatar icons, 4-column metadata grid, reason box,
full-width pill Approve/Reject buttons flush to card bottom.
Part of the View layer in the MVC architecture.
"""

from PyQt6.QtWidgets import (
    QScrollArea, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QDialog, QFormLayout, QComboBox,
    QDateEdit, QTextEdit, QMessageBox, QSizePolicy,
    QGridLayout,
)
from PyQt6.QtCore import pyqtSignal, Qt, QDate
from PyQt6.QtGui  import QColor, QFont

from views.design import (
    PRIMARY, PRIMARY_DARK, DANGER, TEXT_MUTED, WARNING, TEXT, WHITE, INPUT_STYLE
)
from views.widgets import primary_btn_style, ghost_btn_style


# ── Design tokens (matching reference) ────────────────────────────────────────
_TEAL        = "#2BBFBF"
_TEAL_DARK   = "#0E9F9F"
_CORAL       = "#EF6C6C"
_CORAL_DARK  = "#D85858"
_AMBER       = "#F59E0B"
_CARD_BG     = "#FFFFFF"
_PAGE_BG     = "transparent"
_STAT_BG     = "#F0F4F7"
_META_LABEL  = "#9AAFBF"
_META_VAL    = "#1A2A38"
_NAME_COL    = "#111827"
_DEPT_COL    = "#8FA3B1"
_REASON_BG   = "#F5F8FA"
_REASON_BOR  = "#E2EAF0"
_BORDER_COL  = "#E8EEF3"

# Badge colours per status
_BADGE_STYLES = {
    "pending":  ("#FEF3C7", "#D97706"),   # amber
    "approved": ("#E0F5F5", _TEAL_DARK),  # teal
    "rejected": ("#FEE2E2", "#DC2626"),   # red
}


# ══════════════════════════════════════════════════════════════════════════════
#  Helper widgets
# ══════════════════════════════════════════════════════════════════════════════

def _stat_card(label: str, value: str, value_color: str) -> QFrame:
    """Large white stat card: label top-left, big coloured number below."""
    card = QFrame()
    card.setObjectName("statCard")
    card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    card.setFixedHeight(110)
    card.setStyleSheet(
        f"QFrame#statCard {{"
        f"  background:{_STAT_BG};"
        f"  border-radius:16px;"
        f"  border:1px solid {_BORDER_COL};"
        f"}}"
    )
    lay = QVBoxLayout(card)
    lay.setContentsMargins(22, 18, 22, 18)
    lay.setSpacing(6)

    lbl = QLabel(label)
    lbl.setStyleSheet(
        f"color:{_META_LABEL}; font-size:13px; font-weight:600;"
        "background:transparent; border:none;"
    )
    lay.addWidget(lbl)

    val = QLabel(value)
    val.setStyleSheet(
        f"color:{value_color}; font-size:34px; font-weight:700;"
        "background:transparent; border:none;"
    )
    lay.addWidget(val)
    return card


def _badge(status: str) -> QLabel:
    """Soft rounded pill badge."""
    bg, fg = _BADGE_STYLES.get(status.lower(), ("#F0F4F8", _META_LABEL))
    lbl = QLabel(status.capitalize())
    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lbl.setFixedHeight(28)
    lbl.setStyleSheet(
        f"background:{bg}; color:{fg}; border-radius:14px;"
        "font-size:12px; font-weight:700; border:none; padding:0 14px;"
    )
    return lbl


def _meta_col(label: str, value: str) -> QVBoxLayout:
    """Stacked label/value column for the metadata grid."""
    col = QVBoxLayout()
    col.setSpacing(4)

    lbl = QLabel(label)
    lbl.setStyleSheet(
        f"color:{_META_LABEL}; font-size:11px; font-weight:600;"
        "background:transparent; border:none;"
    )

    val = QLabel(value)
    val.setStyleSheet(
        f"color:{_META_VAL}; font-size:14px; font-weight:700;"
        "background:transparent; border:none;"
    )

    col.addWidget(lbl)
    col.addWidget(val)
    return col


# ══════════════════════════════════════════════════════════════════════════════
#  Leave card
# ══════════════════════════════════════════════════════════════════════════════

def _make_leave_card(lv: dict, user_role: str,
                     approve_cb, reject_cb) -> QFrame:
    """
    Build one leave-request card matching the reference design.
    Layout (top → bottom):
        [avatar icon]  [name / dept]  …  [badge]
        [4-col metadata grid]
        [reason box]
        [Approve | Reject]  ← only for pending admin
    """
    card = QFrame()
    card.setObjectName("leaveCard")
    card.setStyleSheet(
        f"QFrame#leaveCard {{"
        f"  background:{_CARD_BG};"
        f"  border-radius:20px;"
        f"  border:1px solid {_BORDER_COL};"
        f"}}"
    )
    card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    outer = QVBoxLayout(card)
    outer.setContentsMargins(0, 0, 0, 0)
    outer.setSpacing(0)

    # ── inner content (padded) ────────────────────────────────────────────────
    inner_w = QWidget()
    inner_w.setStyleSheet("background:transparent;")
    inner   = QVBoxLayout(inner_w)
    inner.setContentsMargins(24, 24, 24, 20)
    inner.setSpacing(0)

    # Header row: avatar | name+dept | stretch | badge
    hdr = QHBoxLayout()
    hdr.setSpacing(14)

    # Teal circular/rounded avatar with calendar icon
    av = QLabel("📅")
    av.setFixedSize(52, 52)
    av.setAlignment(Qt.AlignmentFlag.AlignCenter)
    av.setStyleSheet(
        f"background:{_TEAL}; border-radius:14px;"
        "font-size:22px; border:none;"
    )
    hdr.addWidget(av)

    info = QVBoxLayout()
    info.setSpacing(3)
    nm = QLabel(lv.get("name", ""))
    nm.setStyleSheet(
        f"color:{_NAME_COL}; font-size:16px; font-weight:700;"
        "background:transparent; border:none;"
    )
    dep = QLabel(lv.get("department", "") or "")
    dep.setStyleSheet(
        f"color:{_DEPT_COL}; font-size:13px; font-weight:400;"
        "background:transparent; border:none;"
    )
    info.addWidget(nm)
    info.addWidget(dep)
    hdr.addLayout(info)
    hdr.addStretch()

    status = lv.get("status", "Pending")
    hdr.addWidget(_badge(status))
    inner.addLayout(hdr)
    inner.addSpacing(20)

    # 4-column metadata grid
    meta = QHBoxLayout()
    meta.setSpacing(0)
    dur = lv.get("duration", 1)
    cols = [
        ("Leave Type", lv.get("leave_type", "")),
        ("Start Date",  lv.get("start_date", "")),
        ("End Date",    lv.get("end_date",   "")),
        ("Duration",    f"{dur} day{'s' if dur != 1 else ''}"),
    ]
    for i, (label, value) in enumerate(cols):
        meta.addLayout(_meta_col(label, value))
        if i < len(cols) - 1:
            meta.addStretch()
    inner.addLayout(meta)
    inner.addSpacing(16)

    # Reason box
    if lv.get("reason"):
        reason_frame = QFrame()
        reason_frame.setObjectName("reasonBox")
        reason_frame.setStyleSheet(
            f"QFrame#reasonBox {{"
            f"  background:{_REASON_BG};"
            f"  border-radius:12px;"
            f"  border:1px solid {_REASON_BOR};"
            f"}}"
        )
        rlay = QVBoxLayout(reason_frame)
        rlay.setContentsMargins(14, 10, 14, 12)
        rlay.setSpacing(4)

        rlbl = QLabel("Reason")
        rlbl.setStyleSheet(
            f"color:{_META_LABEL}; font-size:11px; font-weight:600;"
            "background:transparent; border:none;"
        )
        rtxt = QLabel(lv["reason"])
        rtxt.setWordWrap(True)
        rtxt.setStyleSheet(
            f"color:{_META_VAL}; font-size:13px; font-weight:500;"
            "background:transparent; border:none;"
        )
        rlay.addWidget(rlbl)
        rlay.addWidget(rtxt)
        inner.addWidget(reason_frame)
        inner.addSpacing(4)

    outer.addWidget(inner_w)

    # ── Action buttons flush to card bottom ───────────────────────────────────
    if status == "Pending" and user_role == "admin":
        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)
        btn_row.setContentsMargins(24, 0, 24, 20)

        approve = QPushButton("✓   Approve")
        approve.setFixedHeight(52)
        approve.setCursor(Qt.CursorShape.PointingHandCursor)
        approve.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        approve.setStyleSheet(
            f"QPushButton {{"
            f"  background:{_TEAL}; color:white;"
            f"  border:none; border-radius:26px;"
            f"  font-size:15px; font-weight:700;"
            f"}}"
            f"QPushButton:hover {{ background:{_TEAL_DARK}; }}"
        )
        approve.clicked.connect(lambda _, lid=lv["id"]: approve_cb(lid))

        reject = QPushButton("✕   Reject")
        reject.setFixedHeight(52)
        reject.setCursor(Qt.CursorShape.PointingHandCursor)
        reject.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        reject.setStyleSheet(
            f"QPushButton {{"
            f"  background:{_CORAL}; color:white;"
            f"  border:none; border-radius:26px;"
            f"  font-size:15px; font-weight:700;"
            f"}}"
            f"QPushButton:hover {{ background:{_CORAL_DARK}; }}"
        )
        reject.clicked.connect(lambda _, lid=lv["id"]: reject_cb(lid))

        btn_row.addWidget(approve)
        btn_row.addWidget(reject)

        btn_w = QWidget()
        btn_w.setStyleSheet("background:transparent;")
        btn_w.setLayout(btn_row)
        outer.addWidget(btn_w)
    else:
        outer.addSpacing(4)

    return card


# ══════════════════════════════════════════════════════════════════════════════
#  LeavesView
# ══════════════════════════════════════════════════════════════════════════════

class LeavesView(QScrollArea):
    """
    Leave Requests page.

    Signals:
        approve_requested(leave_id)
        reject_requested(leave_id)
        apply_requested(leave_type, start, end, duration, reason)
    """

    approve_requested = pyqtSignal(int)
    reject_requested  = pyqtSignal(int)
    apply_requested   = pyqtSignal(str, str, str, int, str)

    def __init__(self, leaves: list[dict], counts: dict,
                 user_role: str, user_id: int):
        super().__init__()
        self.leaves    = leaves
        self.counts    = counts
        self.user_role = user_role
        self.user_id   = user_id
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setStyleSheet("background:transparent;")
        self._build()

    def _build(self):
        self._container = QWidget()
        self._container.setStyleSheet("background:transparent;")
        self.setWidget(self._container)
        self._lay = QVBoxLayout(self._container)
        self._lay.setContentsMargins(0, 0, 0, 40)
        self._lay.setSpacing(16)
        self._render()

    def _render(self):
        # Clear existing widgets
        while self._lay.count():
            item = self._lay.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        # ── Stat row ──────────────────────────────────────────────────────────
        stat_w = QWidget()
        stat_w.setStyleSheet("background:transparent;")
        sg = QHBoxLayout(stat_w)
        sg.setSpacing(16)
        sg.setContentsMargins(0, 0, 0, 0)
        sg.addWidget(_stat_card("Pending",  str(self.counts.get("pending",  0)), _AMBER))
        sg.addWidget(_stat_card("Approved", str(self.counts.get("approved", 0)), _TEAL))
        sg.addWidget(_stat_card("Rejected", str(self.counts.get("rejected", 0)), _CORAL))
        self._lay.addWidget(stat_w)

        # ── Apply button (employee only) ──────────────────────────────────────
        if self.user_role == "employee":
            apply_btn = QPushButton("+ Apply for Leave")
            apply_btn.setFixedSize(180, 38)
            apply_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            apply_btn.setStyleSheet(
                f"QPushButton {{"
                f"  background:{_TEAL}; color:white;"
                f"  border:none; border-radius:19px;"
                f"  font-size:13px; font-weight:700;"
                f"}}"
                f"QPushButton:hover {{ background:{_TEAL_DARK}; }}"
            )
            apply_btn.clicked.connect(self._open_apply_dialog)
            self._lay.addWidget(apply_btn)

        # ── Leave cards ───────────────────────────────────────────────────────
        for lv in self.leaves:
            card = _make_leave_card(
                lv, self.user_role,
                approve_cb=lambda lid: self.approve_requested.emit(lid),
                reject_cb =lambda lid: self.reject_requested.emit(lid),
            )
            self._lay.addWidget(card)

        if not self.leaves:
            empty = QLabel("No leave requests found.")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet(
                f"color:{_META_LABEL}; font-size:14px; padding:60px;"
                "background:transparent; border:none;"
            )
            self._lay.addWidget(empty)

        self._lay.addStretch()

    def _open_apply_dialog(self):
        dlg = ApplyLeaveDialog(self)
        if dlg.exec():
            data = dlg.get_data()
            self.apply_requested.emit(
                data["leave_type"], data["start_date"],
                data["end_date"], data["duration"], data["reason"]
            )

    def refresh(self, leaves: list[dict], counts: dict):
        """Update data and re-render."""
        self.leaves = leaves
        self.counts = counts
        self._render()


# ══════════════════════════════════════════════════════════════════════════════
#  Apply Leave Dialog
# ══════════════════════════════════════════════════════════════════════════════

class ApplyLeaveDialog(QDialog):
    """Dialog for employees to submit a leave application."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Apply for Leave")
        self.setFixedWidth(420)
        self.setStyleSheet(f"background:{WHITE};")
        self._build()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 28, 28, 28)
        lay.setSpacing(14)

        title = QLabel("Apply for Leave")
        title.setStyleSheet(
            f"color:{_NAME_COL}; font-size:20px; font-weight:700;"
            "background:transparent; border:none;"
        )
        lay.addWidget(title)

        form = QFormLayout()
        form.setSpacing(12)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        def _form_label(text):
            lbl = QLabel(text)
            lbl.setStyleSheet(
                f"color:{_META_LABEL}; font-size:12px; font-weight:600;"
                "background:transparent; border:none;"
            )
            return lbl

        self._type = QComboBox()
        self._type.addItems([
            "Vacation Leave", "Sick Leave", "Personal Leave", "Emergency Leave"
        ])
        self._type.setFixedHeight(38)
        self._type.setStyleSheet(INPUT_STYLE)

        self._start = QDateEdit(QDate.currentDate())
        self._start.setCalendarPopup(True)
        self._start.setFixedHeight(38)
        self._start.setStyleSheet(INPUT_STYLE)

        self._end = QDateEdit(QDate.currentDate())
        self._end.setCalendarPopup(True)
        self._end.setFixedHeight(38)
        self._end.setStyleSheet(INPUT_STYLE)

        self._reason = QTextEdit()
        self._reason.setPlaceholderText("Optional reason…")
        self._reason.setFixedHeight(88)
        self._reason.setStyleSheet(INPUT_STYLE)

        form.addRow(_form_label("Leave Type"), self._type)
        form.addRow(_form_label("Start Date"), self._start)
        form.addRow(_form_label("End Date"),   self._end)
        form.addRow(_form_label("Reason"),     self._reason)
        lay.addLayout(form)

        btns = QHBoxLayout()
        btns.setSpacing(10)
        btns.addStretch()

        cancel = QPushButton("Cancel")
        cancel.setFixedHeight(38)
        cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel.setStyleSheet(ghost_btn_style())
        cancel.clicked.connect(self.reject)
        btns.addWidget(cancel)

        submit = QPushButton("Submit")
        submit.setFixedHeight(38)
        submit.setCursor(Qt.CursorShape.PointingHandCursor)
        submit.setStyleSheet(
            f"QPushButton {{"
            f"  background:{_TEAL}; color:white;"
            f"  border:none; border-radius:19px; padding:0 22px;"
            f"  font-size:13px; font-weight:700;"
            f"}}"
            f"QPushButton:hover {{ background:{_TEAL_DARK}; }}"
        )
        submit.clicked.connect(self._on_submit)
        btns.addWidget(submit)
        lay.addLayout(btns)

    def _on_submit(self):
        dur = (
            self._end.date().toJulianDay()
            - self._start.date().toJulianDay()
            + 1
        )
        if dur < 1:
            QMessageBox.warning(self, "Error",
                                "End date must be on or after start date.")
            return
        self.accept()

    def get_data(self) -> dict:
        dur = (
            self._end.date().toJulianDay()
            - self._start.date().toJulianDay()
            + 1
        )
        return {
            "leave_type": self._type.currentText(),
            "start_date": self._start.date().toString("yyyy-MM-dd"),
            "end_date":   self._end.date().toString("yyyy-MM-dd"),
            "duration":   dur,
            "reason":     self._reason.toPlainText(),
        }