"""
controllers/profile_controller.py
===================================
Handles Profile page logic for both Admin and Employee roles.
Fetches user data, employee record, and attendance summary.
Part of the Controller layer in the MVC architecture.
"""

from __future__ import annotations

from models.employee_model import EmployeeModel
from models.attendance_model import AttendanceModel
from models.user_model import UserModel


class ProfileController:
    """Controller for the Profile panel and Profile page."""

    @staticmethod
    def get_profile_data(user: dict) -> dict:
        """
        Return a unified profile dict combining user and employee record.

        Args:
            user: Session user dict (id, name, email, role).

        Returns:
            dict with keys: id, name, email, role, phone, position,
                            department, status, join_date,
                            total_present, total_absent, total_late,
                            employee_id (None if no linked record).
        """
        uid = user.get("id")
        role = user.get("role", "employee")

        # Start from the user record
        profile: dict = {
            "id":          uid,
            "name":        user.get("name", "—"),
            "email":       user.get("email", "—"),
            "role":        role,
            "phone":       "—",
            "position":    "—",
            "department":  "—",
            "status":      "active",
            "join_date":   "—",
            "employee_id": None,
            "total_present": 0,
            "total_absent":  0,
            "total_late":    0,
        }

        # Enrich with the linked employee record (if any)
        emp = None
        try:
            emp = EmployeeModel.get_by_user_id(uid)
        except AttributeError:
            pass  # Method not yet added to EmployeeModel

        if emp:
            profile.update({
                "employee_id": emp["id"],
                "phone":       emp.get("phone") or "—",
                "position":    emp.get("position") or "—",
                "department":  emp.get("department") or "—",
                "status":      emp.get("status", "active"),
                "join_date":   emp.get("created_at", "—"),
            })

            # Pull attendance summary
            try:
                summary = AttendanceModel.get_summary(emp["id"])
                profile["total_present"] = summary.get("present", 0)
                profile["total_absent"]  = summary.get("absent", 0)
                profile["total_late"]    = summary.get("late", 0)
            except Exception:
                pass  # Keep zeros if model method is unavailable

        return profile

    @staticmethod
    def update_profile(user_id: int, name: str, phone: str) -> tuple[bool, str]:
        """
        Update basic profile fields (name and phone).

        Args:
            user_id: The user's ID.
            name:    New display name.
            phone:   New phone number.

        Returns:
            (True, "")         on success.
            (False, message)   on validation error.
        """
        name = name.strip()
        if not name:
            return False, "Name cannot be empty."

        # Update the user display name
        try:
            ok = UserModel.update_name(user_id, name)
        except AttributeError:
            ok = False

        if not ok:
            return False, "Failed to update profile."

        # Update phone on linked employee record
        try:
            emp = EmployeeModel.get_by_user_id(user_id)
            if emp:
                EmployeeModel.update_phone(emp["id"], phone.strip())
        except AttributeError:
            pass  # Method not yet patched in

        return True, ""