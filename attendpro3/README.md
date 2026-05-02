# AttendPro — Employee Attendance Management System

A fully structured **PyQt6** desktop application following strict **MVC architecture**.

---

## 📁 Project Structure

```
attendpro/
│
├── main.py                        # Entry point — starts the app
│
├── models/                        # MODEL layer — data & business logic
│   ├── __init__.py
│   ├── database.py                # DB connection, init, password hashing
│   ├── user_model.py              # CRUD for users table
│   ├── employee_model.py          # CRUD for employees table
│   ├── attendance_model.py        # Time-in/out logic + queries
│   ├── schedule_model.py          # Schedule queries
│   └── leave_model.py             # Leave request CRUD
│
├── views/                         # VIEW layer — UI only, no business logic
│   ├── __init__.py
│   ├── design.py                  # Color constants & global stylesheet
│   ├── widgets.py                 # Reusable widget factory functions
│   ├── login_view.py              # Login screen
│   ├── sidebar_view.py            # Left navigation sidebar
│   ├── main_window.py             # App shell (topbar + stack + routing)
│   ├── dashboard_view.py          # Dashboard page
│   ├── attendance_view.py         # Attendance clock + history
│   ├── employees_view.py          # Employee card grid + dialogs
│   ├── reports_view.py            # Reports & analytics
│   ├── schedules_view.py          # Shift schedule cards
│   ├── leaves_view.py             # Leave request cards + apply dialog
│   └── pending_view.py            # Pending user approval (admin)
│
├── controllers/                   # CONTROLLER layer — glues View ↔ Model
│   ├── __init__.py
│   ├── auth_controller.py         # Login / logout logic
│   ├── dashboard_controller.py    # Dashboard data aggregation
│   ├── attendance_controller.py   # Time-in / time-out actions
│   ├── employee_controller.py     # Employee CRUD coordination
│   ├── reports_controller.py      # Report data queries
│   ├── schedule_controller.py     # Schedule data retrieval
│   ├── leave_controller.py        # Leave request actions
│   └── pending_controller.py      # Pending user approval actions
│
├── auth/                          # AUTH layer — session management
│   ├── __init__.py
│   └── session.py                 # In-memory session singleton
│
└── attendpro.db                   # SQLite database (auto-created on first run)
```

---

## 🚀 Getting Started

### 1. Install Requirements

```bash
pip install PyQt6
```

### 2. Run the Application

```bash
cd attendpro
python main.py
```

The database (`attendpro.db`) is created automatically on first run with demo data.

---

## 🔑 Demo Credentials

| Role     | Email                          | Password   |
|----------|-------------------------------|------------|
| Admin    | admin@attendpro.com            | admin123   |
| Employee | juan.delacruz@company.com      | emp123     |
| Employee | maria.santos@company.com       | emp123     |

---

## 🏗 MVC Flow

```
User Action
    │
    ▼
View (emits signal)
    │
    ▼
Controller (validates, calls Model)
    │
    ▼
Model (reads/writes DB, returns data)
    │
    ▼
Controller (passes data back to View)
    │
    ▼
View (re-renders with new data)
```

**Key rules enforced:**
- Views **never** import from Models directly.
- Models **never** import from Views or Controllers.
- Controllers are the **only** layer that imports from both.

---

## 👤 User Roles

### Admin
- View all attendance records
- Mark employees as Present
- Add / Edit / Delete employees
- Approve or reject leave requests
- Approve or reject pending user registrations
- View reports & analytics

### Employee
- Time In / Time Out (with automatic late detection after 09:00)
- View personal attendance history
- Apply for leave requests
- View own schedule

---

## 🗄 Database Schema

| Table       | Purpose                              |
|-------------|--------------------------------------|
| users       | Authentication & role management     |
| employees   | Employee profile & department data   |
| attendance  | Time-in, time-out, hours, status     |
| schedules   | Shift type, start/end times          |
| leaves      | Leave applications & approval status |

---

## ✨ Features

- **Secure auth**: SHA-256 password hashing, in-memory session
- **Role-based access**: Admin and Employee views separated
- **Live clock**: Real-time HH:MM:SS display on attendance page
- **Late detection**: Automatic Present/Late status based on 09:00 cutoff
- **Glassmorphism UI**: Frosted card design with drop shadows
- **Smooth animations**: Hover effects on all interactive elements
- **Responsive grid**: Employee cards adapt to content
