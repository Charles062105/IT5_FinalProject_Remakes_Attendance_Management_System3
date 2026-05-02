"""
views/pending_view.py
======================
Pending Users page — admin reviews and approves/rejects registrations.
Part of the View layer in the MVC architecture.
"""

from PyQt6.QtWidgets import (
    QScrollArea, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QLineEdit, QComboBox, QFrame
)
from PyQt6.QtCore import pyqtSignal, Qt
from views.design import PRIMARY, PRIMARY_DARK, DANGER, TEXT, TEXT_MUTED, WARNING
from views.widgets import make_card, stat_card, badge_pill, primary_btn_style


class PendingView(QScrollArea):
    """
    Pending user applications page (Admin only).

    Signals:
        approve_requested(user_id, department, position)
        reject_requested(user_id)
    """

    approve_requested = pyqtSignal(int, str, str)
    reject_requested  = pyqtSignal(int)

    def __init__(self, pending_users: list[dict], status_counts: dict):
        super().__init__()
        self.pending_users  = pending_users
        self.status_counts  = status_counts
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self._build()

    def _build(self):
        self._container = QWidget()
        self.setWidget(self._container)
        self._lay = QVBoxLayout(self._container)
        self._lay.setContentsMargins(0, 0, 0, 32)
        self._lay.setSpacing(16)
        self._render()

    def _render(self):
        while self._lay.count():
            w = self._lay.takeAt(0).widget()
            if w:
                w.deleteLater()

        # Stat row
        s_w = QWidget()
        sg  = QHBoxLayout(s_w)
        sg.setSpacing(16)
        sg.setContentsMargins(0, 0, 0, 0)
        sg.addWidget(stat_card("Pending Review", str(len(self.pending_users)),              WARNING))
        sg.addWidget(stat_card("Approved",       str(self.status_counts.get("approved", 0)), TEXT))
        sg.addWidget(stat_card("Rejected",       str(self.status_counts.get("rejected", 0)), DANGER))
        self._lay.addWidget(s_w)

        # Grid of pending cards
        grid_w = QWidget()
        grid   = QGridLayout(grid_w)
        grid.setSpacing(16)

        for idx, u in enumerate(self.pending_users):
            row, col = divmod(idx, 2)
            grid.addWidget(self._make_pending_card(u), row, col)

        self._lay.addWidget(grid_w)

        if not self.pending_users:
            empty = QLabel("No pending user applications.")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet(f"color:{TEXT_MUTED};font-size:14px;padding:60px;")
            self._lay.addWidget(empty)

        self._lay.addStretch()

    def _make_pending_card(self, u: dict) -> QFrame:
        card = make_card()
        lay  = QVBoxLayout(card)
        lay.setContentsMargins(20, 20, 20, 16)
        lay.setSpacing(8)

        # Header
        hdr = QHBoxLayout()
        av  = QLabel(u["name"][0].upper())
        av.setFixedSize(46, 46)
        av.setAlignment(Qt.AlignmentFlag.AlignCenter)
        av.setStyleSheet(
            f"background:{PRIMARY};border-radius:23px;"
            "color:white;font-weight:700;font-size:17px;"
        )
        hdr.addWidget(av)

        info = QVBoxLayout()
        nm   = QLabel(u["name"])
        nm.setStyleSheet("font-weight:700;font-size:14px;")
        em   = QLabel(u["email"])
        em.setStyleSheet(f"color:{TEXT_MUTED};font-size:12px;")
        info.addWidget(nm)
        info.addWidget(em)
        hdr.addLayout(info)
        hdr.addStretch()
        hdr.addWidget(badge_pill("Pending", "pending"))
        lay.addLayout(hdr)

        # Dept + position selectors
        detail_w = QWidget()
        detail_w.setStyleSheet("background:#F3F7FA;border-radius:10px;")
        det_lay  = QGridLayout(detail_w)
        det_lay.setContentsMargins(12, 10, 12, 10)
        det_lay.setSpacing(8)

        dept_lbl = QLabel("Department")
        dept_lbl.setStyleSheet(f"color:{TEXT_MUTED};font-size:11px;font-weight:600;")
        dept_cb  = QComboBox()
        dept_cb.addItems(["Engineering", "HR", "Marketing", "Sales", "Finance", "General"])
        dept_cb.setStyleSheet(
            "background:white;border:1px solid rgba(43,191,191,0.2);"
            "border-radius:6px;padding:4px 6px;font-size:12px;"
        )

        pos_lbl = QLabel("Position")
        pos_lbl.setStyleSheet(f"color:{TEXT_MUTED};font-size:11px;font-weight:600;")
        pos_inp = QLineEdit()
        pos_inp.setPlaceholderText("Optional")
        pos_inp.setStyleSheet(
            "background:white;border:1px solid rgba(43,191,191,0.2);"
            "border-radius:6px;padding:4px 6px;font-size:12px;"
        )

        det_lay.addWidget(dept_lbl, 0, 0)
        det_lay.addWidget(dept_cb,  1, 0)
        det_lay.addWidget(pos_lbl,  0, 1)
        det_lay.addWidget(pos_inp,  1, 1)
        lay.addWidget(detail_w)

        # Action buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        approve = QPushButton("✓  Approve")
        approve.setStyleSheet(
            f"QPushButton{{background:{PRIMARY};color:white;border:none;"
            "border-radius:10px;padding:9px;font-weight:600;font-size:13px;}}"
            f"QPushButton:hover{{background:{PRIMARY_DARK};}}"
        )
        approve.clicked.connect(
            lambda _, uid=u["id"], dc=dept_cb, pi=pos_inp:
                self.approve_requested.emit(uid, dc.currentText(), pi.text())
        )

        reject = QPushButton("✕  Reject")
        reject.setStyleSheet(
            f"QPushButton{{background:{DANGER};color:white;border:none;"
            "border-radius:10px;padding:9px;font-weight:600;font-size:13px;}}"
            "QPushButton:hover{background:#d85858;}"
        )
        reject.clicked.connect(lambda _, uid=u["id"]: self.reject_requested.emit(uid))

        btn_row.addWidget(approve)
        btn_row.addWidget(reject)
        lay.addLayout(btn_row)
        return card

    def refresh(self, pending_users: list[dict], status_counts: dict):
        """Re-render with updated data."""
        self.pending_users = pending_users
        self.status_counts = status_counts
        self._render()
