"""
views/employees_view.py
========================
Employees page — card grid + Add/Edit/Delete dialogs.
Part of the View layer in the MVC architecture.
"""

from typing import Callable, Optional
from PyQt6.QtWidgets import (
    QScrollArea, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QLineEdit, QComboBox, QFrame,
    QDialog, QFormLayout, QMessageBox
)
from PyQt6.QtCore import pyqtSignal, Qt
from views.design import PRIMARY, PRIMARY_DARK, TEXT, TEXT_MUTED, DANGER, WARNING, WHITE, INPUT_STYLE
from views.widgets import make_card, stat_card, badge_pill, primary_btn_style, ghost_btn_style, danger_btn_style


class EmployeesView(QScrollArea):
    """
    Employees management page.

    Signals:
        add_requested(data):         Emitted with form data dict on add.
        edit_requested(id, data):    Emitted with employee id and updated data.
        delete_requested(id, name):  Emitted when delete is confirmed.
    """

    add_requested    = pyqtSignal(dict)
    edit_requested   = pyqtSignal(int, dict)
    delete_requested = pyqtSignal(int, str)

    def __init__(self, employees: list[dict], stats: dict):
        super().__init__()
        self.employees = employees
        self.stats     = stats
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self._build()

    def _build(self):
        self._container = QWidget()
        self.setWidget(self._container)
        self._lay = QVBoxLayout(self._container)
        self._lay.setContentsMargins(0, 0, 0, 32)
        self._lay.setSpacing(20)
        self._render()

    def _render(self):
        """Re-render the full page content."""
        # Clear layout
        while self._lay.count():
            w = self._lay.takeAt(0).widget()
            if w:
                w.deleteLater()

        # Stat cards
        grid_w = QWidget()
        grid = QHBoxLayout(grid_w)
        grid.setSpacing(16)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.addWidget(stat_card("Total Employees", str(self.stats.get("total",       0)), TEXT))
        grid.addWidget(stat_card("Active",          str(self.stats.get("active",      0)), PRIMARY))
        grid.addWidget(stat_card("Departments",     str(self.stats.get("departments", 0)), WARNING))
        self._lay.addWidget(grid_w)

        # Toolbar
        bar = QHBoxLayout()
        self._search = QLineEdit()
        self._search.setPlaceholderText("🔍  Search employees…")
        self._search.setFixedWidth(340)
        self._search.textChanged.connect(self._filter)
        bar.addWidget(self._search)
        bar.addStretch()

        add_btn = QPushButton("+ Add Employee")
        add_btn.setStyleSheet(primary_btn_style())
        add_btn.clicked.connect(self._open_add_dialog)
        bar.addWidget(add_btn)
        self._lay.addLayout(bar)

        # Employee grid
        self._grid_w = QWidget()
        self._grid   = QGridLayout(self._grid_w)
        self._grid.setSpacing(16)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._lay.addWidget(self._grid_w)
        self._lay.addStretch()

        self._populate_grid("")

    def _populate_grid(self, search: str):
        """Fill the card grid, filtered by search string."""
        while self._grid.count():
            w = self._grid.takeAt(0).widget()
            if w:
                w.deleteLater()

        col, row, cols = 0, 0, 3
        for emp in self.employees:
            if search and search.lower() not in emp["name"].lower() \
                    and search.lower() not in (emp.get("email") or "").lower():
                continue
            card = self._make_emp_card(emp)
            self._grid.addWidget(card, row, col)
            col += 1
            if col >= cols:
                col, row = 0, row + 1

    def _filter(self):
        self._populate_grid(self._search.text() if hasattr(self, "_search") else "")

    def _make_emp_card(self, emp: dict) -> QFrame:
        card = make_card()
        card.setFixedHeight(200)
        lay  = QVBoxLayout(card)
        lay.setContentsMargins(20, 20, 20, 20)
        lay.setSpacing(8)

        # Header
        hdr = QHBoxLayout()
        av  = QLabel(emp["name"][:2].upper())
        av.setFixedSize(48, 48)
        av.setAlignment(Qt.AlignmentFlag.AlignCenter)
        av.setStyleSheet(
            f"background:{PRIMARY};border-radius:12px;color:white;"
            "font-weight:700;font-size:15px;"
        )
        hdr.addWidget(av)

        info_col = QVBoxLayout()
        info_col.addWidget(self._bold_label(emp["name"]))
        info_col.addWidget(self._muted_label(emp.get("position") or ""))
        hdr.addLayout(info_col)
        hdr.addStretch()

        edit_btn = QPushButton("✏")
        edit_btn.setFixedSize(30, 30)
        edit_btn.setStyleSheet(
            f"QPushButton{{background:transparent;border:none;border-radius:8px;"
            f"color:{TEXT_MUTED};font-size:16px;}}"
            f"QPushButton:hover{{background:rgba(43,191,191,0.12);color:{PRIMARY};}}"
        )
        edit_btn.clicked.connect(lambda _, e=emp: self._open_edit_dialog(e))

        del_btn = QPushButton("🗑")
        del_btn.setFixedSize(30, 30)
        del_btn.setStyleSheet(
            f"QPushButton{{background:transparent;border:none;border-radius:8px;"
            f"color:{TEXT_MUTED};font-size:16px;}}"
            f"QPushButton:hover{{background:rgba(239,108,108,0.12);color:{DANGER};}}"
        )
        del_btn.clicked.connect(lambda _, eid=emp["id"], nm=emp["name"]: self._confirm_delete(eid, nm))

        hdr.addWidget(edit_btn)
        hdr.addWidget(del_btn)
        lay.addLayout(hdr)

        lay.addWidget(self._muted_label(f"✉  {emp.get('email', '')}"))

        footer = QHBoxLayout()
        footer.addWidget(badge_pill(emp.get("department") or "General", "active"))
        footer.addStretch()
        footer.addWidget(badge_pill(emp.get("status") or "Active",
                                    (emp.get("status") or "active").lower()))
        lay.addLayout(footer)
        return card

    # ── Dialog launchers ──────────────────────────────────────────────────────
    def _open_add_dialog(self):
        dlg = EmployeeDialog(self, mode="add")
        if dlg.exec():
            self.add_requested.emit(dlg.get_data())

    def _open_edit_dialog(self, emp: dict):
        dlg = EmployeeDialog(self, mode="edit", data=emp)
        if dlg.exec():
            self.edit_requested.emit(emp["id"], dlg.get_data())

    def _confirm_delete(self, emp_id: int, name: str):
        reply = QMessageBox.question(
            self, "Confirm Delete",
            f"Delete employee '{name}'?\nThis action cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.delete_requested.emit(emp_id, name)

    # ── Public refresh ────────────────────────────────────────────────────────
    def refresh(self, employees: list[dict], stats: dict):
        """Called by the main window after a CRUD operation to update the view."""
        self.employees = employees
        self.stats     = stats
        self._render()

    # ── Label helpers ─────────────────────────────────────────────────────────
    @staticmethod
    def _bold_label(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet("font-weight:700;font-size:14px;")
        return lbl

    @staticmethod
    def _muted_label(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet(f"color:{TEXT_MUTED};font-size:12px;")
        return lbl


# ── Employee Add/Edit Dialog ──────────────────────────────────────────────────
class EmployeeDialog(QDialog):
    """Reusable modal for adding or editing an employee."""

    DEPARTMENTS = ["Engineering", "HR", "Marketing", "Sales", "Finance", "General"]

    def __init__(self, parent, mode: str = "add", data: Optional[dict] = None):
        super().__init__(parent)
        self.mode = mode
        self.data = data or {}
        self.setWindowTitle("Add Employee" if mode == "add" else "Edit Employee")
        self.setFixedWidth(460)
        self.setStyleSheet(f"background:{WHITE};border-radius:16px;")
        self._build()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 28, 28, 28)
        lay.setSpacing(12)

        title = QLabel("Add Employee" if self.mode == "add" else "Edit Employee")
        title.setStyleSheet("font-size:18px;font-weight:700;")
        lay.addWidget(title)

        form = QFormLayout()
        form.setSpacing(10)

        self._name  = self._inp(self.data.get("name",     ""), "Juan Dela Cruz")
        self._email = self._inp(self.data.get("email",    ""), "juan@company.com")
        self._phone = self._inp(self.data.get("phone",    ""), "+63 917 000 0000")
        self._pos   = self._inp(self.data.get("position", ""), "Senior Developer")

        self._dept = QComboBox()
        self._dept.addItems(self.DEPARTMENTS)
        self._dept.setStyleSheet(INPUT_STYLE)
        if self.data.get("department") in self.DEPARTMENTS:
            self._dept.setCurrentText(self.data["department"])

        self._status = QComboBox()
        self._status.addItems(["Active", "Inactive"])
        self._status.setStyleSheet(INPUT_STYLE)
        if self.data.get("status") == "Inactive":
            self._status.setCurrentIndex(1)

        form.addRow("Full Name *",  self._name)
        form.addRow("Email *",      self._email)
        form.addRow("Phone",        self._phone)
        form.addRow("Position",     self._pos)
        form.addRow("Department",   self._dept)
        form.addRow("Status",       self._status)
        lay.addLayout(form)

        # Buttons
        btns = QHBoxLayout()
        btns.addStretch()

        cancel = QPushButton("Cancel")
        cancel.setStyleSheet(ghost_btn_style())
        cancel.clicked.connect(self.reject)
        btns.addWidget(cancel)

        save = QPushButton("Add Employee" if self.mode == "add" else "Save Changes")
        save.setStyleSheet(primary_btn_style())
        save.clicked.connect(self._on_save)
        btns.addWidget(save)

        lay.addLayout(btns)

    def _inp(self, value: str, placeholder: str) -> QLineEdit:
        inp = QLineEdit(value)
        inp.setPlaceholderText(placeholder)
        inp.setStyleSheet(INPUT_STYLE)
        return inp

    def _on_save(self):
        if not self._name.text().strip() or not self._email.text().strip():
            QMessageBox.warning(self, "Validation Error", "Name and Email are required.")
            return
        self.accept()

    def get_data(self) -> dict:
        """Return form values as a dict."""
        return {
            "name":       self._name.text().strip(),
            "email":      self._email.text().strip(),
            "phone":      self._phone.text().strip(),
            "position":   self._pos.text().strip(),
            "department": self._dept.currentText(),
            "status":     self._status.currentText(),
        }
