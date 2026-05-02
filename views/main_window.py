"""
views/main_window.py
=====================
MainWindow — the application shell.
"""

from datetime import datetime
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QLabel, QPushButton, QStackedWidget, QMessageBox,
)
from PyQt6.QtGui import QPainter, QLinearGradient, QBrush, QColor
from PyQt6.QtCore import Qt

from views.design import PRIMARY, TEXT, TEXT_MUTED, BG_START, BG_MID, BG_END, STYLESHEET

from views.sidebar_view          import SidebarView
from views.employee_sidebar_view import EmployeeSidebarView

from controllers.auth_controller       import AuthController
from controllers.dashboard_controller  import DashboardController
from controllers.attendance_controller import AttendanceController
from controllers.employee_controller   import EmployeeController
from controllers.reports_controller    import ReportsController
from controllers.schedule_controller   import ScheduleController
from controllers.leave_controller      import LeaveController
from controllers.pending_controller    import PendingController
from controllers.profile_controller    import ProfileController
from views.profile_panel_view          import ProfilePanel
from models.user_model                 import UserModel

import views.admin    as admin_views
import views.employee as emp_views


_PAGE_META: dict[str, tuple[str, str]] = {
    "dashboard":  ("Good day 👋",           "Dashboard"),
    "attendance": ("My Attendance ⏱",        "Attendance"),
    "employees":  ("Manage Team 👥",          "Employees"),
    "reports":    ("Analytics Dashboard 📊",  "Reports"),
    "schedules":  ("Your Schedule 🕐",        "Schedules"),
    "leaves":     ("Manage Requests 🌴",      "Leave Requests"),
    "pending":    ("User Applications 👥",    "Pending Users"),
}

_ADMIN_PAGES:    set[str] = {"dashboard", "attendance", "employees",
                               "reports", "schedules", "leaves", "pending"}
_EMPLOYEE_PAGES: set[str] = {"dashboard", "attendance", "schedules", "leaves"}


class MainWindow(QMainWindow):

    def __init__(self, user: dict, on_logout_callback):
        super().__init__()
        self.user            = user
        self._on_logout      = on_logout_callback
        self._pages: dict[str, QWidget] = {}
        self._is_admin       = user.get("role") == "admin"
        self._profile_panel  = None

        self.setWindowTitle("AttendPro")
        self.setMinimumSize(1200, 780)
        self.setStyleSheet(STYLESHEET)

        self._build_ui()
        self._navigate("dashboard")

    def paintEvent(self, event):
        painter = QPainter(self)
        grad = QLinearGradient(0, 0, self.width(), self.height())
        grad.setColorAt(0.0, QColor(BG_START))
        grad.setColorAt(0.5, QColor(BG_MID))
        grad.setColorAt(1.0, QColor(BG_END))
        painter.fillRect(self.rect(), QBrush(grad))

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        if self._is_admin:
            pending_count = UserModel.get_pending_count()
            self._sidebar = SidebarView(user=self.user, pending_count=pending_count)
        else:
            self._sidebar = EmployeeSidebarView(user=self.user)

        self._sidebar.nav_clicked.connect(self._navigate)
        self._sidebar.logout_clicked.connect(self._logout)
        self._sidebar.profile_clicked.connect(self._open_profile_panel)
        root.addWidget(self._sidebar)

        right = QWidget()
        right.setStyleSheet("background:transparent;")
        right_lay = QVBoxLayout(right)
        right_lay.setContentsMargins(0, 0, 0, 0)
        right_lay.setSpacing(0)
        right_lay.addWidget(self._build_topbar())

        self._stack = QStackedWidget()
        self._stack.setStyleSheet("background:transparent;")
        right_lay.addWidget(self._stack)
        root.addWidget(right)

    def _build_topbar(self) -> QWidget:
        bar = QWidget()
        bar.setFixedHeight(80)
        bar.setStyleSheet("background:transparent;")
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(28, 16, 28, 0)
        lay.setSpacing(12)

        self._greeting_lbl = QLabel("")
        self._greeting_lbl.setStyleSheet(
            f"color:{PRIMARY};font-size:12px;font-weight:600;background:transparent;"
        )
        self._page_title = QLabel("")
        self._page_title.setStyleSheet(
            f"color:{TEXT};font-size:26px;font-weight:700;background:transparent;"
        )
        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        title_col.addWidget(self._greeting_lbl)
        title_col.addWidget(self._page_title)
        lay.addLayout(title_col)
        lay.addStretch()

        bell = QPushButton()
        bell.setFixedSize(40, 40)
        bell.setToolTip("Notifications")
        bell.setStyleSheet(
            "QPushButton{"
            "  background:rgba(255,255,255,180);"
            "  border:none; border-radius:20px; font-size:18px;"
            "}"
            "QPushButton:hover{background:white;}"
        )
        bell.setText("🔔")
        lay.addWidget(bell)

        chip = QWidget()
        chip.setFixedHeight(40)
        chip.setStyleSheet("background:rgba(255,255,255,180); border-radius:20px;")
        chip_lay = QHBoxLayout(chip)
        chip_lay.setContentsMargins(6, 4, 14, 4)
        chip_lay.setSpacing(8)

        av = QLabel(self.user["name"][0].upper())
        av.setFixedSize(30, 30)
        av.setAlignment(Qt.AlignmentFlag.AlignCenter)
        av.setStyleSheet(
            f"background:{PRIMARY}; border-radius:15px;"
            "color:white; font-size:12px; font-weight:700;"
        )
        chip_lay.addWidget(av)

        name_lbl = QLabel(self.user["name"].split()[0])
        name_lbl.setStyleSheet(
            f"color:{TEXT};font-size:13px;font-weight:600;background:transparent;"
        )
        chip_lay.addWidget(name_lbl)
        lay.addWidget(chip)

        return bar

    def _navigate(self, page_key: str) -> None:
        allowed = _ADMIN_PAGES if self._is_admin else _EMPLOYEE_PAGES
        if page_key not in allowed:
            return

        self._sidebar.set_active(page_key)

        hour = datetime.now().hour
        if hour < 12:
            time_greeting = "Good morning 👋"
        elif hour < 17:
            time_greeting = "Good afternoon 👋"
        else:
            time_greeting = "Good evening 👋"

        meta = _PAGE_META.get(page_key, (time_greeting, page_key.title()))
        self._greeting_lbl.setText(
            time_greeting if page_key == "dashboard" else meta[0]
        )
        self._page_title.setText(meta[1])

        if page_key not in self._pages:
            page = self._build_page(page_key)
            if page is None:
                return
            wrapper = QWidget()
            wrapper.setStyleSheet("background:transparent;")
            wlay = QVBoxLayout(wrapper)
            wlay.setContentsMargins(28, 8, 28, 0)
            wlay.addWidget(page)
            self._stack.addWidget(wrapper)
            self._pages[page_key] = wrapper

        self._stack.setCurrentWidget(self._pages[page_key])

    def _build_page(self, key: str) -> QWidget | None:
        role = self.user["role"]
        uid  = self.user["id"]
        vp   = admin_views if self._is_admin else emp_views

        if key == "dashboard":
            stats        = DashboardController.get_stats()
            log          = DashboardController.get_attendance_log()
            emp_stats    = DashboardController.get_employee_stats()
            leave_counts = DashboardController.get_leave_counts()
            view = vp.DashboardView(
                stats, log, role,
                emp_stats=emp_stats,
                leave_counts=leave_counts,
            )

            def _refresh_dashboard():
                view.reload(
                    DashboardController.get_stats(),
                    DashboardController.get_attendance_log(),
                    emp_stats=DashboardController.get_employee_stats(),
                    leave_counts=DashboardController.get_leave_counts(),
                )
                if self._is_admin:
                    self._sidebar.update_pending_count(UserModel.get_pending_count())

            view.mark_present_requested.connect(
                lambda eid: DashboardController.mark_employee_present(eid))
            view.mark_absent_requested.connect(
                lambda eid: DashboardController.mark_employee_absent(eid))
            view.checkout_requested.connect(
                lambda eid: DashboardController.checkout_employee(eid))
            view.refresh_requested.connect(_refresh_dashboard)
            view.navigate_requested.connect(self._navigate)
            return view

        elif key == "attendance":
            emp     = AttendanceController.get_employee_for_user(uid)
            history = AttendanceController.get_history(emp["id"]) if emp else []
            log     = AttendanceController.get_admin_log()
            view    = vp.AttendanceView(role, emp, history, log)

            def on_time_in():
                if emp:
                    ok, msg = AttendanceController.handle_time_in(emp["id"])
                    (QMessageBox.information if ok else QMessageBox.warning)(
                        self, "✅ Time In" if ok else "Already Timed In", msg)

            def on_time_out():
                if emp:
                    ok, msg = AttendanceController.handle_time_out(emp["id"])
                    (QMessageBox.information if ok else QMessageBox.warning)(
                        self, "✅ Time Out" if ok else "Error", msg)

            view.time_in_requested.connect(on_time_in)
            view.time_out_requested.connect(on_time_out)

            if self._is_admin:
                def _att_refresh():
                    view.reload(AttendanceController.get_admin_log())

                view.mark_present_requested.connect(
                    lambda eid: (DashboardController.mark_employee_present(eid),
                                 _att_refresh()))
                view.mark_absent_requested.connect(
                    lambda eid: (DashboardController.mark_employee_absent(eid),
                                 _att_refresh()))
                view.checkout_requested.connect(
                    lambda eid: (DashboardController.checkout_employee(eid),
                                 _att_refresh()))

            return view

        elif key == "employees":
            if not self._is_admin:
                return None
            employees = EmployeeController.get_all()
            stats     = EmployeeController.get_stats()
            view      = admin_views.EmployeesView(employees, stats)

            def _refresh_emp():
                view.refresh(EmployeeController.get_all(), EmployeeController.get_stats())

            def on_add(data):
                ok, msg = EmployeeController.add_employee(**data)
                _refresh_emp() if ok else QMessageBox.warning(self, "Error", msg)

            def on_edit(emp_id, data):
                ok, msg = EmployeeController.edit_employee(emp_id, **data)
                _refresh_emp() if ok else QMessageBox.warning(self, "Error", msg)

            def on_delete(emp_id, _name):
                EmployeeController.delete_employee(emp_id)
                _refresh_emp()

            view.add_requested.connect(on_add)
            view.edit_requested.connect(on_edit)
            view.delete_requested.connect(on_delete)
            return view

        elif key == "reports":
            if not self._is_admin:
                return None
            summary = ReportsController.get_summary_stats()
            monthly = ReportsController.get_monthly_summary()
            return admin_views.ReportsView(summary, monthly)

        elif key == "schedules":
            schedules = ScheduleController.get_schedules_for_user(self.user)
            employees = ScheduleController.get_all_employees() if self._is_admin else []
            view      = vp.SchedulesView(schedules, employees=employees)

            def _refresh_schedules():
                view.refresh(ScheduleController.get_schedules_for_user(self.user), employees)

            def on_schedule_saved(emp_id, shift_type, start, end, days):
                err = ScheduleController.add_schedule(emp_id, shift_type, start, end, days)
                QMessageBox.warning(self, "Error", err) if err else _refresh_schedules()

            def on_schedule_deleted(schedule_id):
                err = ScheduleController.delete_schedule(schedule_id)
                QMessageBox.warning(self, "Error", err) if err else _refresh_schedules()

            view.schedule_saved.connect(on_schedule_saved)
            view.delete_requested.connect(on_schedule_deleted)
            return view

        elif key == "leaves":
            leaves = LeaveController.get_leaves_for_user(self.user)
            counts = LeaveController.get_status_counts(leaves)
            view   = vp.LeavesView(leaves, counts, role, uid)

            def _refresh_leaves():
                lv = LeaveController.get_leaves_for_user(self.user)
                view.refresh(lv, LeaveController.get_status_counts(lv))

            def on_apply(leave_type, start, end, duration, reason):
                ok, msg = LeaveController.apply_leave(uid, leave_type, start, end, duration, reason)
                _refresh_leaves() if ok else QMessageBox.warning(self, "Error", msg)

            view.approve_requested.connect(
                lambda lid: (LeaveController.approve_leave(lid), _refresh_leaves()))
            view.reject_requested.connect(
                lambda lid: (LeaveController.reject_leave(lid), _refresh_leaves()))
            view.apply_requested.connect(on_apply)
            return view

        elif key == "pending":
            if not self._is_admin:
                return None
            pending = PendingController.get_pending_users()
            counts  = PendingController.get_status_counts()
            view    = admin_views.PendingView(pending, counts)

            def _refresh_pending():
                view.refresh(PendingController.get_pending_users(),
                             PendingController.get_status_counts())
                self._sidebar.update_pending_count(UserModel.get_pending_count())

            def on_approve(uid_, dept, pos):
                PendingController.approve_user(uid_, dept, pos)
                _refresh_pending()

            view.approve_requested.connect(on_approve)
            view.reject_requested.connect(
                lambda uid_: (PendingController.reject_user(uid_), _refresh_pending()))
            return view

        return None

    # ── Profile panel ─────────────────────────────────────────────────────────

    def _open_profile_panel(self) -> None:
        if self._profile_panel is not None:
            self._profile_panel.close_panel()
            self._profile_panel = None

        profile_data = ProfileController.get_profile_data(self.user)
        central      = self.centralWidget()
        panel        = ProfilePanel(profile_data, parent=central)
        panel.closed.connect(lambda: setattr(self, "_profile_panel", None))
        panel.profile_updated.connect(self._save_profile)
        self._profile_panel = panel
        panel.show_panel()

    def _save_profile(self, name: str, phone: str) -> None:
        ok, msg = ProfileController.update_profile(self.user["id"], name, phone)
        if ok:
            self.user["name"] = name
        else:
            QMessageBox.warning(self, "Error", msg)

    # ─────────────────────────────────────────────────────────────────────────

    def _logout(self) -> None:
        self.close()
        self._on_logout()