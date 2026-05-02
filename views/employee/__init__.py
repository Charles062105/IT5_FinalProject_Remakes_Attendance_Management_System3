"""
views/employee/__init__.py
==========================
Employee view package.
Exports all page views accessible to the employee role.
"""

from views.employee.dashboard_view  import DashboardView
from views.employee.attendance_view import AttendanceView
from views.employee.schedules_view  import SchedulesView
from views.employee.leaves_view     import LeavesView

__all__ = [
    "DashboardView",
    "AttendanceView",
    "SchedulesView",
    "LeavesView",
]
