"""
models/profile_model_patches.py
=================================
Patch methods to add to existing models for Profile feature support.

INSTRUCTIONS: These methods need to be added to their respective model files:
  - EmployeeModel.get_by_user_id()  → models/employee_model.py
  - EmployeeModel.update_phone()    → models/employee_model.py
  - AttendanceModel.get_summary()   → models/attendance_model.py
  - UserModel.update_name()         → models/user_model.py

Each method is shown as a standalone function with the SQL it uses.
Copy-paste the method bodies into the respective class.

Part of the Model layer in the MVC architecture.
"""

# ── Paste into EmployeeModel class ────────────────────────────────────────────

"""
@staticmethod
def get_by_user_id(user_id: int) -> dict | None:
    \"\"\"Return the employee record linked to a user_id, or None.\"\"\"
    from models.database import get_connection
    with get_connection() as conn:
        row = conn.execute(
            \"\"\"
            SELECT e.*, u.email
            FROM employees e
            JOIN users u ON u.id = e.user_id
            WHERE e.user_id = ?
            LIMIT 1
            \"\"\",
            (user_id,),
        ).fetchone()
    return dict(row) if row else None


@staticmethod
def update_phone(emp_id: int, phone: str) -> None:
    \"\"\"Update the phone number for an employee record.\"\"\"
    from models.database import get_connection
    with get_connection() as conn:
        conn.execute(
            "UPDATE employees SET phone = ? WHERE id = ?",
            (phone, emp_id),
        )
        conn.commit()
"""

# ── Paste into AttendanceModel class ──────────────────────────────────────────

"""
@staticmethod
def get_summary(emp_id: int) -> dict:
    \"\"\"Return counts of present/late/absent for an employee.\"\"\"
    from models.database import get_connection
    with get_connection() as conn:
        rows = conn.execute(
            \"\"\"
            SELECT status, COUNT(*) as cnt
            FROM attendance
            WHERE employee_id = ?
            GROUP BY status
            \"\"\",
            (emp_id,),
        ).fetchall()
    summary = {"present": 0, "late": 0, "absent": 0}
    for row in rows:
        key = row["status"].lower() if row["status"] else "absent"
        if key in summary:
            summary[key] = row["cnt"]
    return summary
"""

# ── Paste into UserModel class ────────────────────────────────────────────────

"""
@staticmethod
def update_name(user_id: int, name: str) -> bool:
    \"\"\"Update the display name for a user. Returns True on success.\"\"\"
    from models.database import get_connection
    try:
        with get_connection() as conn:
            conn.execute(
                "UPDATE users SET name = ? WHERE id = ?",
                (name, user_id),
            )
            conn.commit()
        return True
    except Exception:
        return False
"""