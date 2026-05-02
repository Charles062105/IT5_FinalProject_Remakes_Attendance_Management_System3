"""
auth/session.py
===============
Session management — stores the currently logged-in user in memory.
Part of the Auth layer in the MVC architecture.
"""

from typing import Optional


class Session:
    """
    Simple in-memory session holder.
    A single instance is shared across the app to track the logged-in user.
    """

    def __init__(self):
        self._user: Optional[dict] = None

    def login(self, user: dict) -> None:
        """Store the authenticated user dict in the session."""
        self._user = user

    def logout(self) -> None:
        """Clear the session."""
        self._user = None

    @property
    def user(self) -> Optional[dict]:
        """Return the current user dict, or None if not logged in."""
        return self._user

    @property
    def is_authenticated(self) -> bool:
        """True if a user is currently logged in."""
        return self._user is not None

    @property
    def is_admin(self) -> bool:
        """True if the current user has the admin role."""
        return self._user is not None and self._user.get("role") == "admin"

    @property
    def user_id(self) -> Optional[int]:
        """Return the current user's ID, or None."""
        return self._user["id"] if self._user else None

    @property
    def role(self) -> str:
        """Return the current user's role string."""
        return self._user.get("role", "") if self._user else ""


# Singleton instance used across the entire application
session = Session()
