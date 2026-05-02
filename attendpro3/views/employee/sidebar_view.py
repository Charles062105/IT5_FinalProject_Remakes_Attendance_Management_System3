"""
views/employee_sidebar_view.py
===============================
Sidebar for the Employee role.
Shows only: Dashboard, Attendance, Schedules, Leaves.
Reuses all icon painters and nav-button logic from SidebarView.

Part of the View layer in the MVC architecture.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QScrollArea, QWidget, QVBoxLayout

from views.sidebar_view import (
    SidebarView,
    draw_dashboard,
    draw_attendance,
    draw_schedules,
    draw_leaves,
)


class EmployeeSidebarView(SidebarView):
    """
    Sidebar restricted to employee-accessible pages.
    Inherits the full sidebar shell (including profile_clicked signal)
    and overrides _build_nav() to show only the four employee pages.
    """

    def __init__(self, user: dict | None = None):
        # pending_count is irrelevant for employees
        super().__init__(user=user, pending_count=0)

    # ── Override: employee-only nav ───────────────────────────────────────────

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

        self._add_section("Main")
        self._add_nav("dashboard",  "Dashboard",  draw_dashboard)
        self._add_nav("attendance", "Attendance", draw_attendance)

        self._add_section("My Workspace")
        self._add_nav("schedules", "Schedules", draw_schedules)
        self._add_nav("leaves",    "Leaves",    draw_leaves)

        self._nav_lay.addStretch()
        scroll.setWidget(inner)
        return scroll