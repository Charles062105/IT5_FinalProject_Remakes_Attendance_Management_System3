"""
models/schedule_model.py
========================
Schedule data access layer.
Part of the Model layer in the MVC architecture.
"""

from models.database import get_connection


class ScheduleModel:
    """Encapsulates all schedule-related database operations."""

    @staticmethod
    def get_all() -> list[dict]:
        """Return all schedules joined with employee info."""
        conn = get_connection()
        rows = conn.execute("""
            SELECT s.*, e.name, e.department
            FROM schedules s
            JOIN employees e ON s.employee_id = e.id
            ORDER BY e.name
        """).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_by_employee(emp_id: int) -> list[dict]:
        """Return schedules for a specific employee."""
        conn = get_connection()
        rows = conn.execute("""
            SELECT s.*, e.name, e.department
            FROM schedules s
            JOIN employees e ON s.employee_id = e.id
            WHERE s.employee_id = ?
        """, (emp_id,)).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def create(
        employee_id: int,
        shift_type: str,
        start_time: str,
        end_time: str,
        working_days: str,
    ) -> int:
        """
        Insert a new schedule row.

        Returns:
            The new schedule's primary key (id).
        """
        conn = get_connection()
        cur = conn.execute(
            """INSERT INTO schedules
                   (employee_id, shift_type, start_time, end_time, working_days)
               VALUES (?, ?, ?, ?, ?)""",
            (employee_id, shift_type, start_time, end_time, working_days),
        )
        conn.commit()
        new_id = cur.lastrowid
        conn.close()
        return new_id

    @staticmethod
    def delete(schedule_id: int) -> None:
        """Delete a schedule by primary key."""
        conn = get_connection()
        conn.execute("DELETE FROM schedules WHERE id = ?", (schedule_id,))
        conn.commit()
        conn.close()