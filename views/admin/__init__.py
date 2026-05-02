"""
views/admin/__init__.py
========================
Re-exports all admin-facing view classes.
The new main_window.py imports this package as `admin_views`.
"""

from views.admin.dashboard_view  import DashboardView
from views.admin.attendance_view import AttendanceView
from views.admin.employees_view  import EmployeesView
from views.admin.reports_view    import ReportsView
from views.admin.schedules_view  import SchedulesView
from views.admin.leaves_view     import LeavesView
from views.admin.pending_view    import PendingView

__all__ = [
    "DashboardView", "AttendanceView", "EmployeesView",
    "ReportsView", "SchedulesView", "LeavesView", "PendingView",
]