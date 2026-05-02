"""
views/employee/__init__.py
===========================
Re-exports all employee-facing view classes.
The new main_window.py imports this package as `emp_views`.
"""

from views.dashboard_view  import DashboardView
from views.attendance_view import AttendanceView
from views.schedules_view  import SchedulesView
from views.leaves_view     import LeavesView

__all__ = [
    "DashboardView", "AttendanceView", "SchedulesView", "LeavesView",
]