"""
models/leave_model.py
=====================
Leave request data access layer.
Part of the Model layer in the MVC architecture.
"""

from models.database import get_connection


class LeaveModel:
    """Encapsulates all leave-related database operations."""

    @staticmethod
    def get_all() -> list[dict]:
        """Return all leave requests, newest first."""
        conn = get_connection()
        rows = conn.execute("""
            SELECT l.*, e.name, e.department
            FROM leaves l
            JOIN employees e ON l.employee_id = e.id
            ORDER BY l.created_at DESC
        """).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_by_employee(emp_id: int) -> list[dict]:
        """Return leave requests for a specific employee."""
        conn = get_connection()
        rows = conn.execute("""
            SELECT l.*, e.name, e.department
            FROM leaves l
            JOIN employees e ON l.employee_id = e.id
            WHERE l.employee_id = ?
            ORDER BY l.created_at DESC
        """, (emp_id,)).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_status_counts(leaves: list[dict]) -> dict:
        """Count leaves by status from an already-fetched list."""
        return {
            "pending":  sum(1 for lv in leaves if lv["status"] == "Pending"),
            "approved": sum(1 for lv in leaves if lv["status"] == "Approved"),
            "rejected": sum(1 for lv in leaves if lv["status"] == "Rejected"),
        }

    @staticmethod
    def create(emp_id: int, leave_type: str, start_date: str,
               end_date: str, duration: int, reason: str = "") -> None:
        """Insert a new leave application."""
        conn = get_connection()
        conn.execute(
            "INSERT INTO leaves (employee_id, leave_type, start_date, end_date, duration, reason) VALUES (?,?,?,?,?,?)",
            (emp_id, leave_type, start_date, end_date, duration, reason)
        )
        conn.commit()
        conn.close()

    @staticmethod
    def update_status(leave_id: int, status: str) -> None:
        """Approve or reject a leave request."""
        conn = get_connection()
        conn.execute("UPDATE leaves SET status=? WHERE id=?", (status, leave_id))
        conn.commit()
        conn.close()
