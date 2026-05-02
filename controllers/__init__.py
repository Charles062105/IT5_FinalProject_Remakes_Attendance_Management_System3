"""
controllers/__init__.py
========================
Exports all controller classes for convenient importing.
"""

from controllers.auth_controller import AuthController
from controllers.dashboard_controller import DashboardController
from controllers.attendance_controller import AttendanceController
from controllers.employee_controller import EmployeeController
from controllers.reports_controller import ReportsController
from controllers.schedule_controller import ScheduleController
from controllers.leave_controller import LeaveController
from controllers.pending_controller import PendingController

__all__ = [
    "AuthController",
    "DashboardController",
    "AttendanceController",
    "EmployeeController",
    "ReportsController",
    "ScheduleController",
    "LeaveController",
    "PendingController",
]
