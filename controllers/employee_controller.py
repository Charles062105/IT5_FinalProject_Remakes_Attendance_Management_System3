"""
controllers/employee_controller.py
====================================
Handles Employee management page logic.
Coordinates CRUD operations between the View and EmployeeModel.
Part of the Controller layer in the MVC architecture.
"""

from models.employee_model import EmployeeModel


class EmployeeController:
    """Controller for the Employees management page."""

    @staticmethod
    def get_all(search: str = "") -> list[dict]:
        """
        Return all employees, optionally filtered by search term.

        Args:
            search: Substring to match against name or email.

        Returns:
            List of employee dicts.
        """
        return EmployeeModel.get_all(search)

    @staticmethod
    def get_stats() -> dict:
        """
        Return aggregate employee statistics for the stat cards.

        Returns:
            dict with keys: total, active, departments
        """
        return EmployeeModel.get_stats()

    @staticmethod
    def add_employee(name: str, email: str, phone: str,
                     position: str, department: str, status: str) -> tuple[bool, str]:
        """
        Create a new employee record.

        Returns:
            (True, "")        on success
            (False, message)  on validation error or duplicate email
        """
        name  = name.strip()
        email = email.strip()

        if not name or not email:
            return False, "Name and Email are required."

        emp_id = EmployeeModel.create(
            name=name, email=email, phone=phone.strip(),
            position=position.strip(), department=department, status=status
        )

        if emp_id == -1:
            return False, "An employee with that email already exists."

        return True, ""

    @staticmethod
    def edit_employee(emp_id: int, name: str, email: str, phone: str,
                      position: str, department: str, status: str) -> tuple[bool, str]:
        """
        Update an existing employee record.

        Returns:
            (True, "")        on success
            (False, message)  on validation error or duplicate email
        """
        name  = name.strip()
        email = email.strip()

        if not name or not email:
            return False, "Name and Email are required."

        ok = EmployeeModel.update(
            emp_id=emp_id, name=name, email=email, phone=phone.strip(),
            position=position.strip(), department=department, status=status
        )

        if not ok:
            return False, "An employee with that email already exists."

        return True, ""

    @staticmethod
    def delete_employee(emp_id: int) -> None:
        """Delete an employee record."""
        EmployeeModel.delete(emp_id)
