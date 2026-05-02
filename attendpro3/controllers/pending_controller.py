"""
controllers/pending_controller.py
===================================
Handles the Pending Users page logic (Admin only).
Part of the Controller layer in the MVC architecture.
"""

import sqlite3
from models.user_model import UserModel
from models.employee_model import EmployeeModel
from models.database import get_connection


class PendingController:
    """Controller for approving or rejecting pending user registrations."""

    @staticmethod
    def get_pending_users() -> list[dict]:
        """Return all users awaiting approval."""
        return UserModel.get_all_pending()

    @staticmethod
    def get_status_counts() -> dict:
        """Return approved/rejected user counts for stat cards."""
        return UserModel.get_status_counts()

    @staticmethod
    def approve_user(user_id: int, department: str, position: str = "") -> None:
        """
        Approve a pending user and create their employee record.

        Args:
            user_id:    ID of the user to approve.
            department: Department to assign in the employee record.
            position:   Optional job title.
        """
        UserModel.approve(user_id)

        user = UserModel.get_by_id(user_id)
        if user:
            EmployeeModel.create(
                name=user["name"],
                email=user["email"],
                department=department,
                position=position or "",
                user_id=user_id,
                status="Active",
            )

    @staticmethod
    def reject_user(user_id: int) -> None:
        """Reject a pending user application."""
        UserModel.reject(user_id)
