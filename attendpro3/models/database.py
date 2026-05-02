"""
models/database.py
==================
Database initialization, connection management, and seeding.
Part of the Model layer in the MVC architecture.
"""

import os
import sqlite3
import hashlib

# ── Path configuration ────────────────────────────────────────────────────────
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "attendpro.db")


def get_connection() -> sqlite3.Connection:
    """Return a SQLite connection with row factory enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def hash_password(pw: str) -> str:
    """Hash a plain-text password using SHA-256."""
    return hashlib.sha256(pw.encode()).hexdigest()


def check_password(pw: str, hashed: str) -> bool:
    """
    Verify a password against its hash.
    Supports SHA-256 and werkzeug pbkdf2/scrypt formats.
    """
    if hashlib.sha256(pw.encode()).hexdigest() == hashed:
        return True
    if hashed.startswith(("pbkdf2:", "scrypt:")):
        try:
            from werkzeug.security import check_password_hash
            return check_password_hash(hashed, pw)
        except ImportError:
            pass
    return False


def init_db() -> None:
    """
    Create all tables and seed demo data if no admin exists.
    Safe to call multiple times — uses IF NOT EXISTS guards.
    """
    conn = get_connection()
    cur = conn.cursor()

    # ── Schema ────────────────────────────────────────────────────────────────
    cur.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL,
            email      TEXT NOT NULL UNIQUE,
            password   TEXT NOT NULL,
            role       TEXT NOT NULL DEFAULT 'employee',
            status     TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS employees (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER REFERENCES users(id) ON DELETE SET NULL,
            name       TEXT NOT NULL,
            email      TEXT NOT NULL UNIQUE,
            phone      TEXT,
            position   TEXT,
            department TEXT,
            status     TEXT NOT NULL DEFAULT 'Active',
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS attendance (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
            date        TEXT NOT NULL,
            time_in     TEXT,
            time_out    TEXT,
            hours       REAL,
            status      TEXT NOT NULL DEFAULT 'Absent',
            created_at  TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS schedules (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id  INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
            shift_type   TEXT NOT NULL DEFAULT 'Morning Shift',
            start_time   TEXT NOT NULL DEFAULT '08:00',
            end_time     TEXT NOT NULL DEFAULT '17:00',
            working_days TEXT NOT NULL DEFAULT 'Mon,Tue,Wed,Thu,Fri',
            created_at   TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS leaves (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
            leave_type  TEXT NOT NULL,
            start_date  TEXT NOT NULL,
            end_date    TEXT NOT NULL,
            duration    INTEGER NOT NULL DEFAULT 1,
            reason      TEXT,
            status      TEXT NOT NULL DEFAULT 'Pending',
            created_at  TEXT NOT NULL DEFAULT (datetime('now'))
        );
    """)
    conn.commit()

    # Skip seeding if admin already exists
    if conn.execute("SELECT 1 FROM users WHERE role='admin'").fetchone():
        conn.close()
        return

    # ── Seed: Admin user ──────────────────────────────────────────────────────
    admin_pw = hash_password("admin123")
    cur.execute(
        "INSERT INTO users (name, email, password, role, status) VALUES (?,?,?,?,?)",
        ("Admin", "admin@attendpro.com", admin_pw, "admin", "approved")
    )

    # ── Seed: Employees ───────────────────────────────────────────────────────
    emp_pw = hash_password("emp123")
    employees = [
        ("Juan Dela Cruz",  "juan.delacruz@company.com",  "Senior Developer",   "Engineering", "+63 917 123 4567"),
        ("Pedro Reyes",     "pedro.reyes@company.com",    "HR Manager",         "HR",          "+63 917 234 5678"),
        ("Maria Santos",    "maria.santos@company.com",   "Marketing Lead",     "Marketing",   "+63 917 345 6789"),
        ("Richmon Abelgas", "richmon.abelgas@company.com","HR Specialist",       "HR",          "+63 917 456 7890"),
        ("Ana Garcia",      "ana.garcia@company.com",     "Frontend Developer", "Engineering", "+63 917 567 8901"),
    ]
    for name, email, position, dept, phone in employees:
        cur.execute(
            "INSERT INTO users (name, email, password, role, status) VALUES (?,?,?,?,?)",
            (name, email, emp_pw, "employee", "approved")
        )
        uid = cur.lastrowid
        cur.execute(
            "INSERT INTO employees (user_id, name, email, phone, position, department) VALUES (?,?,?,?,?,?)",
            (uid, name, email, phone, position, dept)
        )
        eid = cur.lastrowid
        shift, start, end = "Morning Shift", "08:00", "17:00"
        if dept == "HR":
            start, end = "09:00", "18:00"
        elif dept == "Marketing":
            shift, start, end = "Flexible", "10:00", "19:00"
        cur.execute(
            "INSERT INTO schedules (employee_id, shift_type, start_time, end_time) VALUES (?,?,?,?)",
            (eid, shift, start, end)
        )

    # ── Seed: Sample leaves ───────────────────────────────────────────────────
    cur.execute("SELECT id FROM employees")
    eids = [r[0] for r in cur.fetchall()]
    if eids:
        leaves_data = [
            (eids[0], "Vacation Leave",  "2026-05-01", "2026-05-05", 5, "Family vacation",     "Pending"),
            (eids[2], "Sick Leave",      "2026-04-25", "2026-04-26", 2, "Medical appointment", "Approved"),
            (eids[1], "Personal Leave",  "2026-05-10", "2026-05-10", 1, "Personal matter",     "Pending"),
        ] if len(eids) > 2 else [(eids[0], "Vacation Leave", "2026-05-01", "2026-05-05", 5, "Family vacation", "Pending")]
        for row in leaves_data:
            cur.execute(
                "INSERT INTO leaves (employee_id,leave_type,start_date,end_date,duration,reason,status) VALUES (?,?,?,?,?,?,?)",
                row
            )

    # ── Seed: Pending applicant users ────────────────────────────────────────
    for name, email in [
        ("Carlos Rodriguez", "carlos.rodriguez@email.com"),
        ("Lisa Chen",        "lisa.chen@email.com"),
        ("Michael Brown",    "michael.brown@email.com"),
    ]:
        cur.execute(
            "INSERT INTO users (name, email, password, role, status) VALUES (?,?,?,?,?)",
            (name, email, emp_pw, "employee", "pending")
        )

    conn.commit()
    conn.close()
