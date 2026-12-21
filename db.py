"""SQLite storage for StaffSync."""
import os
import sqlite3
from contextlib import closing
from datetime import date

DB_PATH = os.environ.get("STAFFSYNC_DB", "staffsync.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS employees (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    department TEXT NOT NULL,
    role TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS attendance (
    employee_id INTEGER NOT NULL REFERENCES employees(id),
    day TEXT NOT NULL,
    status TEXT NOT NULL,
    PRIMARY KEY (employee_id, day)
);
CREATE TABLE IF NOT EXISTS leaves (
    id INTEGER PRIMARY KEY,
    employee_id INTEGER NOT NULL REFERENCES employees(id),
    start_day TEXT NOT NULL,
    end_day TEXT NOT NULL,
    reason TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Pending'
);
"""


def run(sql, args=()):
    """Run one statement and return any rows as dictionaries."""
    with closing(sqlite3.connect(DB_PATH)) as con, con:
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        return [dict(r) for r in con.execute(sql, args).fetchall()]


def init():
    with closing(sqlite3.connect(DB_PATH)) as con, con:
        con.executescript(SCHEMA)


def add_employee(name, email, department, role):
    values = [v.strip() for v in (name, email, department, role)]
    if not all(values):
        raise ValueError("Fill in every field.")
    values[1] = values[1].lower()
    try:
        run("INSERT INTO employees (name, email, department, role) VALUES (?,?,?,?)", values)
    except sqlite3.IntegrityError:
        raise ValueError("An employee with this email already exists.")


def employees(active_only=False):
    where = "WHERE active = 1" if active_only else ""
    return run(f"SELECT * FROM employees {where} ORDER BY name")


def set_active(employee_id, active):
    run("UPDATE employees SET active = ? WHERE id = ?", (int(active), employee_id))


def mark_attendance(employee_id, day, status):
    run("INSERT OR REPLACE INTO attendance VALUES (?,?,?)", (employee_id, day.isoformat(), status))


def attendance(day):
    return run(
        "SELECT e.name, e.department, a.status FROM attendance a "
        "JOIN employees e ON e.id = a.employee_id WHERE a.day = ? ORDER BY e.name",
        (day.isoformat(),),
    )


def request_leave(employee_id, start: date, end: date, reason):
    if end < start:
        raise ValueError("The end date is before the start date.")
    if not reason.strip():
        raise ValueError("Enter a reason.")
    overlap = run(
        "SELECT 1 FROM leaves WHERE employee_id = ? AND status != 'Rejected' "
        "AND start_day <= ? AND end_day >= ?",
        (employee_id, end.isoformat(), start.isoformat()),
    )
    if overlap:
        raise ValueError("This overlaps an existing leave request.")
    run(
        "INSERT INTO leaves (employee_id, start_day, end_day, reason) VALUES (?,?,?,?)",
        (employee_id, start.isoformat(), end.isoformat(), reason.strip()),
    )


def leaves():
    return run(
        "SELECT l.id, e.name, l.start_day, l.end_day, l.reason, l.status FROM leaves l "
        "JOIN employees e ON e.id = l.employee_id ORDER BY l.id DESC"
    )


def decide_leave(leave_id, status):
    run("UPDATE leaves SET status = ? WHERE id = ?", (status, leave_id))
