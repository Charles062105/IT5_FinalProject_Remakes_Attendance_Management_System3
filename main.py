"""
main.py
=======
AttendPro — Employee Attendance Management System
Entry point for the PyQt6 desktop application.
"""

import sys
from PyQt6.QtWidgets import QApplication

from models.database import init_db
from views.design import STYLESHEET
from views.login_view import LoginView
from views.main_window import MainWindow
from controllers.auth_controller import AuthController
from auth.session import session


_login_window: LoginView | None  = None
_main_window:  MainWindow | None = None


def launch_main_window(user: dict) -> None:
    global _login_window, _main_window
    if _login_window:
        _login_window.hide()
    _main_window = MainWindow(user, on_logout_callback=show_login)
    _main_window.show()


def show_login() -> None:
    global _login_window

    _login_window = LoginView()
    auth_ctrl = AuthController(on_login_success=launch_main_window)

    # ── Login ──────────────────────────────────────────────────────────────
    def on_login(email: str, password: str):
        error = auth_ctrl.handle_login(email, password)
        if error:
            _login_window.show_error(error)

    _login_window.login_submitted.connect(on_login)

    # ── Register ───────────────────────────────────────────────────────────
    def on_register(name: str, email: str, phone: str,
                    position: str, department: str,
                    password: str, confirm: str):
        error = auth_ctrl.handle_register(
            name, email, phone, position, department, password, confirm
        )
        if error:
            _login_window.show_error(error)
        else:
            _login_window._switch_tab("login")
            _login_window.show_error(
                "✅ Account created! Please wait for admin approval before signing in."
            )

    _login_window.register_submitted.connect(on_register)

    _login_window.show()


def main() -> None:
    init_db()
    app = QApplication(sys.argv)
    app.setApplicationName("AttendPro")
    app.setStyle("Fusion")
    app.setStyleSheet(STYLESHEET)
    show_login()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()