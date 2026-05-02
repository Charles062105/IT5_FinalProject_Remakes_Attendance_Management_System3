"""
models/attendance_model.py
==========================
Attendance data access layer.
Handles all database operations related to the attendance table.
Part of the Model layer in the MVC architecture.
"""

from datetime import date, datetime
from typing import Optional
from models.database import get_connection

# ── Business rules ────────────────────────────────────────────────────────────
LATE_CUTOFF = "09:00"   # Employees clocking in after this time are marked Late


class AttendanceModel:
    """Encapsulates all attendance-related database operations."""

    @staticmethod
    def get_today_log(target_date: Optional[str] = None) -> list[dict]:
        """
        Return attendance log for all employees on a given date.
        Defaults to today. Employees with no record show status=Absent.
        """
        d = target_date or date.today().isoformat()
        conn = get_connection()
        rows = conn.execute("""
            SELECT e.id AS employee_id, e.name, e.department,
                   a.id AS attendance_id,
                   a.time_in, a.time_out, a.hours, a.status
            FROM employees e
            LEFT JOIN attendance a ON e.id = a.employee_id AND a.date = ?
            ORDER BY e.name
        """, (d,)).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_by_employee(emp_id: int, limit: int = 30) -> list[dict]:
        """Return the most recent attendance records for one employee."""
        conn = get_connection()
        rows = conn.execute(
            "SELECT * FROM attendance WHERE employee_id=? ORDER BY date DESC LIMIT ?",
            (emp_id, limit)
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_today_record(emp_id: int) -> Optional[dict]:
        """Return today's attendance record for an employee, or None."""
        today = date.today().isoformat()
        conn  = get_connection()
        row   = conn.execute(
            "SELECT * FROM attendance WHERE employee_id=? AND date=?", (emp_id, today)
        ).fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def time_in(emp_id: int) -> tuple[bool, str]:
        """
        Record a Time-In for today.

        Returns:
            (True, status_message)  on success
            (False, error_message)  if already timed in
        """
        today  = date.today().isoformat()
        now    = datetime.now().strftime("%H:%M:%S")
        status = "Late" if now[:5] > LATE_CUTOFF else "Present"

        conn     = get_connection()
        existing = conn.execute(
            "SELECT id FROM attendance WHERE employee_id=? AND date=?", (emp_id, today)
        ).fetchone()

        if existing:
            conn.close()
            return False, "Already timed in today."

        conn.execute(
            "INSERT INTO attendance (employee_id, date, time_in, status) VALUES (?,?,?,?)",
            (emp_id, today, now, status)
        )
        conn.commit()
        conn.close()
        return True, f"Time-In recorded at {now} — {status}"

    @staticmethod
    def time_out(emp_id: int) -> tuple[bool, str]:
        """
        Record a Time-Out for today.

        Returns:
            (True, hours_worked_message)  on success
            (False, error_message)        if no time-in or already timed out
        """
        today = date.today().isoformat()
        now   = datetime.now().strftime("%H:%M:%S")

        conn = get_connection()
        rec  = conn.execute(
            "SELECT * FROM attendance WHERE employee_id=? AND date=?", (emp_id, today)
        ).fetchone()

        if not rec:
            conn.close()
            return False, "No Time-In record found for today."
        if rec["time_out"]:
            conn.close()
            return False, "Already timed out today."

        t_in  = datetime.strptime(rec["time_in"], "%H:%M:%S")
        t_out = datetime.strptime(now, "%H:%M:%S")
        hrs   = round((t_out - t_in).seconds / 3600, 2)

        conn.execute(
            "UPDATE attendance SET time_out=?, hours=? WHERE id=?",
            (now, hrs, rec["id"])
        )
        conn.commit()
        conn.close()
        return True, f"Time-Out recorded at {now}. Hours worked: {hrs}"

    @staticmethod
    def mark_present(emp_id: int) -> None:
        """
        Admin action: mark an employee as Present for today.
        Records current time as Check In. Updates existing record if one exists.
        """
        today = date.today().isoformat()
        now   = datetime.now().strftime("%H:%M:%S")
        conn  = get_connection()
        existing = conn.execute(
            "SELECT id FROM attendance WHERE employee_id=? AND date=?", (emp_id, today)
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE attendance SET status='Present', time_in=? WHERE id=?",
                (now, existing["id"])
            )
        else:
            conn.execute(
                "INSERT INTO attendance (employee_id, date, time_in, status) VALUES (?,?,?,?)",
                (emp_id, today, now, "Present")
            )
        conn.commit()
        conn.close()

    @staticmethod
    def mark_absent(emp_id: int) -> None:
        """
        Admin action: mark an employee as Absent for today.
        Clears time_in, time_out, and hours if a record already exists.
        If no record exists, inserts one with status='Absent'.
        """
        today = date.today().isoformat()
        conn  = get_connection()
        existing = conn.execute(
            "SELECT id FROM attendance WHERE employee_id=? AND date=?", (emp_id, today)
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE attendance SET status='Absent', time_in=NULL, time_out=NULL, hours=NULL WHERE id=?",
                (existing["id"],)
            )
        else:
            conn.execute(
                "INSERT INTO attendance (employee_id, date, time_in, status) VALUES (?,?,NULL,'Absent')",
                (emp_id, today)
            )
        conn.commit()
        conn.close()

    @staticmethod
    def get_daily_stats(target_date: Optional[str] = None) -> dict:
        """Return present / late / absent counts for a given date."""
        d = target_date or date.today().isoformat()
        conn = get_connection()

        total_active = conn.execute(
            "SELECT COUNT(*) FROM employees WHERE status='Active'"
        ).fetchone()[0]
        present = conn.execute(
            "SELECT COUNT(*) FROM attendance WHERE date=? AND status='Present'", (d,)
        ).fetchone()[0]
        late    = conn.execute(
            "SELECT COUNT(*) FROM attendance WHERE date=? AND status='Late'", (d,)
        ).fetchone()[0]
        conn.close()

        absent = max(0, total_active - present - late)
        return {"present": present, "late": late, "absent": absent}

    @staticmethod
    def get_monthly_summary() -> list[dict]:
        """Return per-month attendance summary for the last 6 months."""
        conn = get_connection()
        rows = conn.execute("""
            SELECT strftime('%Y-%m', date) AS month,
                   SUM(CASE WHEN status='Present' THEN 1 ELSE 0 END) AS present,
                   SUM(CASE WHEN status='Late'    THEN 1 ELSE 0 END) AS late,
                   SUM(CASE WHEN status='Absent'  THEN 1 ELSE 0 END) AS absent
            FROM attendance
            GROUP BY month
            ORDER BY month DESC
            LIMIT 6
        """).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_report_stats() -> dict:
        """Aggregate statistics used by the Reports page."""
        conn = get_connection()
        today = date.today().isoformat()

        total_active = conn.execute(
            "SELECT COUNT(*) FROM employees WHERE status='Active'"
        ).fetchone()[0]
        absent_today = total_active - conn.execute(
            "SELECT COUNT(*) FROM attendance WHERE date=? AND status!='Absent'", (today,)
        ).fetchone()[0]

        rows = conn.execute("""
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN status='Present' OR status='Late' THEN 1 ELSE 0 END) AS present
            FROM attendance
        """).fetchone()

        avg_att = round(
            (rows["present"] / max(rows["total"], 1)) * 100, 1
        ) if rows and rows["total"] else 0

        avg_hrs = conn.execute(
            "SELECT AVG(hours) FROM attendance WHERE hours IS NOT NULL"
        ).fetchone()[0] or 0

        conn.close()
        return {
            "avg_attendance": avg_att,
            "total_employees": total_active,
            "avg_hours": round(avg_hrs, 1),
            "absent_today": max(0, absent_today),
        }

    @staticmethod
    def get_summary(emp_id: int) -> dict:
        """Return total counts of Present, Late, and Absent for one employee."""
        conn = get_connection()
        rows = conn.execute(
            """
            SELECT status, COUNT(*) as cnt
            FROM attendance
            WHERE employee_id = ?
            GROUP BY status
            """,
            (emp_id,)
        ).fetchall()
        conn.close()
        summary = {"present": 0, "late": 0, "absent": 0}
        for row in rows:
            key = row["status"].lower() if row["status"] else "absent"
            if key in summary:
                summary[key] = row["cnt"]
        return summary