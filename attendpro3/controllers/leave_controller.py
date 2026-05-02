"""
controllers/leave_controller.py
=================================
Handles Leave Requests page logic.
Part of the Controller layer in the MVC architecture.
"""

from models.leave_model import LeaveModel
from models.employee_model import EmployeeModel


class LeaveController:
    """Controller for the Leave Requests page."""

    @staticmethod
    def get_leaves_for_user(user: dict) -> list[dict]:
        """
        Return leave requests scoped to the user's role.

        - Admin sees all requests.
        - Employee sees only their own.
        """
        if user["role"] == "admin":
            return LeaveModel.get_all()

        emp = EmployeeModel.get_by_user_id(user["id"])
        if emp:
            return LeaveModel.get_by_employee(emp["id"])
        return []

    @staticmethod
    def get_status_counts(leaves: list[dict]) -> dict:
        """Return pending/approved/rejected counts from a leave list."""
        return LeaveModel.get_status_counts(leaves)

    @staticmethod
    def apply_leave(user_id: int, leave_type: str, start_date: str,
                    end_date: str, duration: int, reason: str) -> tuple[bool, str]:
        """
        Submit a new leave application.

        Returns:
            (True, "")        on success
            (False, message)  if no employee record linked to user
        """
        emp = EmployeeModel.get_by_user_id(user_id)
        if not emp:
            return False, "No employee record found for your account."

        if duration < 1:
            return False, "End date must be on or after start date."

        LeaveModel.create(
            emp_id=emp["id"], leave_type=leave_type,
            start_date=start_date, end_date=end_date,
            duration=duration, reason=reason
        )
        return True, ""

    @staticmethod
    def approve_leave(leave_id: int) -> None:
        """Mark a leave request as Approved."""
        LeaveModel.update_status(leave_id, "Approved")

    @staticmethod
    def reject_leave(leave_id: int) -> None:
        """Mark a leave request as Rejected."""
        LeaveModel.update_status(leave_id, "Rejected")
