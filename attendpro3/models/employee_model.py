"""
models/employee_model.py
========================
Employee data access layer.
Handles all database operations related to the employees table.
Part of the Model layer in the MVC architecture.
"""

import sqlite3
from typing import Optional
from models.database import get_connection


class EmployeeModel:
    """Encapsulates all employee-related database operations."""

    @staticmethod
    def get_all(search: str = "") -> list[dict]:
        """
        Return all employees ordered by name.
        Optionally filters by name or email substring.
        """
        conn = get_connection()
        if search:
            q = f"%{search}%"
            rows = conn.execute(
                "SELECT * FROM employees WHERE name LIKE ? OR email LIKE ? ORDER BY name",
                (q, q)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM employees ORDER BY name").fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_by_id(emp_id: int) -> Optional[dict]:
        """Fetch a single employee by primary key."""
        conn = get_connection()
        row = conn.execute("SELECT * FROM employees WHERE id=?", (emp_id,)).fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def get_by_user_id(user_id: int) -> Optional[dict]:
        """Fetch the employee record linked to a given user_id."""
        conn = get_connection()
        row = conn.execute("SELECT * FROM employees WHERE user_id=?", (user_id,)).fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def get_stats() -> dict:
        """Return aggregate statistics about the employee roster."""
        conn = get_connection()
        total  = conn.execute("SELECT COUNT(*) FROM employees").fetchone()[0]
        active = conn.execute("SELECT COUNT(*) FROM employees WHERE status='Active'").fetchone()[0]
        depts  = conn.execute(
            "SELECT COUNT(DISTINCT department) FROM employees WHERE department IS NOT NULL"
        ).fetchone()[0]
        conn.close()
        return {"total": total, "active": active, "departments": depts}

    @staticmethod
    def create(name: str, email: str, phone: str = "", position: str = "",
               department: str = "General", status: str = "Active",
               user_id: Optional[int] = None) -> int:
        """
        Insert a new employee record.
        Returns the new row's primary key, or -1 on duplicate email.
        """
        conn = get_connection()
        try:
            cur = conn.execute(
                "INSERT INTO employees (user_id, name, email, phone, position, department, status) VALUES (?,?,?,?,?,?,?)",
                (user_id, name, email, phone, position, department, status)
            )
            conn.commit()
            return cur.lastrowid
        except sqlite3.IntegrityError:
            return -1
        finally:
            conn.close()

    @staticmethod
    def update(emp_id: int, name: str, email: str, phone: str = "",
               position: str = "", department: str = "General",
               status: str = "Active") -> bool:
        """
        Update an existing employee record.
        Returns True on success, False on duplicate email.
        """
        conn = get_connection()
        try:
            conn.execute(
                "UPDATE employees SET name=?,email=?,phone=?,position=?,department=?,status=? WHERE id=?",
                (name, email, phone, position, department, status, emp_id)
            )
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()

    @staticmethod
    def delete(emp_id: int) -> None:
        """Delete an employee record (cascades to attendance, schedules, leaves)."""
        conn = get_connection()
        conn.execute("DELETE FROM employees WHERE id=?", (emp_id,))
        conn.commit()
        conn.close()

    @staticmethod
    def update_phone(emp_id: int, phone: str) -> None:
        """Update the phone number for an employee record."""
        conn = get_connection()
        conn.execute(
            "UPDATE employees SET phone=? WHERE id=?",
            (phone, emp_id)
        )
        conn.commit()
        conn.close()