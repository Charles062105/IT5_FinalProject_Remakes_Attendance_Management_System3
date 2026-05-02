"""
models/user_model.py
====================
User data access layer.
Handles all database operations related to the users table.
Part of the Model layer in the MVC architecture.
"""

from typing import Optional
from models.database import get_connection, hash_password, check_password


class UserModel:
    """Encapsulates all user-related database operations."""

    @staticmethod
    def get_by_email(email: str) -> Optional[dict]:
        """Fetch a single user record by email address."""
        conn = get_connection()
        row = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def get_by_id(user_id: int) -> Optional[dict]:
        """Fetch a single user record by primary key."""
        conn = get_connection()
        row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def get_all_pending() -> list[dict]:
        """Return all users with status='pending', newest first."""
        conn = get_connection()
        rows = conn.execute(
            "SELECT * FROM users WHERE status='pending' ORDER BY created_at DESC"
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_status_counts() -> dict:
        """Return counts of approved and rejected users."""
        conn = get_connection()
        approved = conn.execute("SELECT COUNT(*) FROM users WHERE status='approved'").fetchone()[0]
        rejected = conn.execute("SELECT COUNT(*) FROM users WHERE status='rejected'").fetchone()[0]
        conn.close()
        return {"approved": approved, "rejected": rejected}

    @staticmethod
    def get_pending_count() -> int:
        """Return the number of pending user applications."""
        conn = get_connection()
        count = conn.execute("SELECT COUNT(*) FROM users WHERE status='pending'").fetchone()[0]
        conn.close()
        return count

    @staticmethod
    def create(name: str, email: str, password: str, role: str = "employee", status: str = "pending") -> int:
        """
        Insert a new user record.
        Returns the new row's primary key.
        """
        conn = get_connection()
        pw_hash = hash_password(password)
        cur = conn.execute(
            "INSERT INTO users (name, email, password, role, status) VALUES (?,?,?,?,?)",
            (name, email, pw_hash, role, status)
        )
        conn.commit()
        uid = cur.lastrowid
        conn.close()
        return uid

    @staticmethod
    def approve(user_id: int) -> None:
        """Set a user's status to 'approved'."""
        conn = get_connection()
        conn.execute("UPDATE users SET status='approved' WHERE id=?", (user_id,))
        conn.commit()
        conn.close()

    @staticmethod
    def reject(user_id: int) -> None:
        """Set a user's status to 'rejected'."""
        conn = get_connection()
        conn.execute("UPDATE users SET status='rejected' WHERE id=?", (user_id,))
        conn.commit()
        conn.close()

    @staticmethod
    def authenticate(email: str, password: str) -> Optional[dict]:
        """
        Validate login credentials.
        Returns the user dict on success, or None on failure.
        """
        user = UserModel.get_by_email(email)
        if user and check_password(password, user["password"]):
            return user
        return None

    @staticmethod
    def update_name(user_id: int, name: str) -> bool:
        """Update the display name for a user. Returns True on success."""
        conn = get_connection()
        try:
            conn.execute(
                "UPDATE users SET name=? WHERE id=?",
                (name, user_id)
            )
            conn.commit()
            return True
        except Exception:
            return False
        finally:
            conn.close()