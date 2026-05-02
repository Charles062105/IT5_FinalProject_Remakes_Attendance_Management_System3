"""
controllers/attendance_controller.py
======================================
Handles Attendance page logic.
Manages Time-In / Time-Out actions and history retrieval.
Part of the Controller layer in the MVC architecture.
"""

from models.attendance_model import AttendanceModel
from models.employee_model import EmployeeModel


class AttendanceController:
    """Controller for the Attendance page."""

    @staticmethod
    def get_employee_for_user(user_id: int):
        """Return the employee record linked to the given user_id."""
        return EmployeeModel.get_by_user_id(user_id)

    @staticmethod
    def handle_time_in(emp_id: int) -> tuple[bool, str]:
        """
        Process a Time-In request.

        Returns:
            (success: bool, message: str)
        """
        return AttendanceModel.time_in(emp_id)

    @staticmethod
    def handle_time_out(emp_id: int) -> tuple[bool, str]:
        """
        Process a Time-Out request.

        Returns:
            (success: bool, message: str)
        """
        return AttendanceModel.time_out(emp_id)

    @staticmethod
    def get_history(emp_id: int, limit: int = 30) -> list[dict]:
        """Return the attendance history for an employee."""
        return AttendanceModel.get_by_employee(emp_id, limit)

    @staticmethod
    def get_admin_log(target_date: str = None) -> list[dict]:
        """Return the full attendance log for admin view."""
        return AttendanceModel.get_today_log(target_date)
