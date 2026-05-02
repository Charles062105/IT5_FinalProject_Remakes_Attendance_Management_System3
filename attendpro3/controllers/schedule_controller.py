"""
controllers/schedule_controller.py
====================================
Handles Schedules page data retrieval and mutations.
Part of the Controller layer in the MVC architecture.
"""

from typing import Optional

from models.schedule_model import ScheduleModel
from models.employee_model import EmployeeModel


class ScheduleController:
    """Controller for the Schedules page."""

    @staticmethod
    def get_schedules_for_user(user: dict) -> list[dict]:
        """
        Return schedules appropriate for the given user's role.
        - Admin  : all schedules
        - Employee: only their own schedule
        """
        if user["role"] == "admin":
            return ScheduleModel.get_all()

        emp = EmployeeModel.get_by_user_id(user["id"])
        if emp:
            return ScheduleModel.get_by_employee(emp["id"])
        return []

    @staticmethod
    def get_all_employees() -> list[dict]:
        """Return all employees (used to populate the Add Schedule dialog)."""
        return EmployeeModel.get_all()

    @staticmethod
    def add_schedule(
        employee_id: int,
        shift_type: str,
        start_time: str,
        end_time: str,
        working_days: str,
    ) -> Optional[str]:
        """
        Persist a new schedule.

        Returns:
            None on success, or an error string on failure.
        """
        if not employee_id:
            return "Please select an employee."
        if not start_time or not end_time:
            return "Start and end times are required."
        if not working_days:
            return "At least one working day must be selected."

        try:
            ScheduleModel.create(
                employee_id=employee_id,
                shift_type=shift_type,
                start_time=start_time,
                end_time=end_time,
                working_days=working_days,
            )
        except Exception as e:
            return f"Failed to save schedule: {e}"

        return None

    @staticmethod
    def delete_schedule(schedule_id: int) -> Optional[str]:
        """
        Delete a schedule by id.

        Returns:
            None on success, or an error string on failure.
        """
        try:
            ScheduleModel.delete(schedule_id)
        except Exception as e:
            return f"Failed to delete schedule: {e}"
        return None