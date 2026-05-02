"""
controllers/dashboard_controller.py
=====================================
Handles Dashboard page logic.
Fetches aggregated data from Models and provides it to the View.
Part of the Controller layer in the MVC architecture.
"""

from models.attendance_model import AttendanceModel
from models.employee_model   import EmployeeModel
from models.leave_model      import LeaveModel


class DashboardController:
    """Controller for the Dashboard page."""

    @staticmethod
    def get_stats() -> dict:
        """Return today's attendance statistics for the stat cards."""
        return AttendanceModel.get_daily_stats()

    @staticmethod
    def get_attendance_log(target_date: str = None) -> list[dict]:
        """Return the attendance log for a given date (defaults to today)."""
        return AttendanceModel.get_today_log(target_date)

    @staticmethod
    def get_employee_stats() -> dict:
        """Return employee roster stats (total, active, departments)."""
        return EmployeeModel.get_stats()

    @staticmethod
    def get_leave_counts() -> dict:
        """Return leave request counts by status."""
        leaves = LeaveModel.get_all()
        return LeaveModel.get_status_counts(leaves)

    @staticmethod
    def mark_employee_present(emp_id: int) -> None:
        """Admin action: mark an employee Present for today."""
        AttendanceModel.mark_present(emp_id)

    @staticmethod
    def mark_employee_absent(emp_id: int) -> None:
        """Admin action: mark an employee Absent for today."""
        AttendanceModel.mark_absent(emp_id)

    @staticmethod
    def checkout_employee(emp_id: int) -> None:
        """
        Admin action: record a Check Out for an employee who has
        already timed in but not yet timed out.
        Delegates to AttendanceModel.time_out which calculates hours.
        """
        AttendanceModel.time_out(emp_id)