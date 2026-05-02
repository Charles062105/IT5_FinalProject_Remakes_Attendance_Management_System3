"""
controllers/auth_controller.py
================================
Handles authentication flow: login validation, registration, logout.
"""

from typing import Callable, Optional
from models.user_model import UserModel
from models.database import get_connection
from auth.session import session


class AuthController:

    def __init__(self, on_login_success: Callable[[dict], None]):
        self._on_success = on_login_success

    def handle_login(self, email: str, password: str) -> Optional[str]:
        email    = email.strip()
        password = password.strip()

        if not email or not password:
            return "Please fill in all fields."

        user = UserModel.authenticate(email, password)
        if user is None:
            return "Invalid email or password."
        if user["status"] == "pending":
            return "Your account is pending admin approval."
        if user["status"] == "rejected":
            return "Your account has been rejected. Please contact admin."

        session.login(user)
        self._on_success(user)
        return None

    def handle_register(
        self,
        name: str,
        email: str,
        phone: str,
        position: str,
        department: str,
        password: str,
        confirm: str,
    ) -> Optional[str]:
        """
        Create a new user (status='pending') AND a matching employees row.
        Returns None on success, or an error string on failure.
        """
        if UserModel.get_by_email(email):
            return "An account with that email already exists."

        conn = get_connection()
        try:
            cur = conn.cursor()

            # 1. Insert into users
            from models.database import hash_password
            pw_hash = hash_password(password)
            cur.execute(
                "INSERT INTO users (name, email, password, role, status) VALUES (?,?,?,?,?)",
                (name, email, pw_hash, "employee", "pending")
            )
            user_id = cur.lastrowid

            # 2. Insert into employees (links to the user row)
            cur.execute(
                """INSERT INTO employees
                       (user_id, name, email, phone, position, department, status)
                   VALUES (?, ?, ?, ?, ?, ?, 'Active')""",
                (user_id, name, email, phone, position, department)
            )

            conn.commit()
        except Exception as e:
            conn.rollback()
            return f"Registration failed: {e}"
        finally:
            conn.close()

        return None

    def handle_logout(self, on_logout: Callable) -> None:
        session.logout()
        on_logout()