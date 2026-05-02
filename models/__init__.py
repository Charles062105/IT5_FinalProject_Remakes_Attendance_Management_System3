"""
models/__init__.py
==================
Exports all model classes for convenient importing.
"""

from models.database import get_connection, init_db, hash_password, check_password
from models.user_model import UserModel
from models.employee_model import EmployeeModel
from models.attendance_model import AttendanceModel
from models.schedule_model import ScheduleModel
from models.leave_model import LeaveModel

__all__ = [
    "get_connection", "init_db", "hash_password", "check_password",
    "UserModel", "EmployeeModel", "AttendanceModel", "ScheduleModel", "LeaveModel",
]
