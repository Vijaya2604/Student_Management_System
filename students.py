"""Student CRUD + search + pagination."""
from datetime import date

from . import validators as v
from .db import cursor
from .errors import SMSError

SORTABLE = {"student_id", "roll_no", "first_name", "last_name", "admission_date"}
_COLUMNS = ("student_id, roll_no, first_name, last_name, email, phone, dob, gender, "
            "address, admission_date")


def add_student(data):
    """data keys: roll_no, first_name, last_name, email, dob, gender [, phone, address, admission_date]."""
    row = v.clean(data, v.STUDENT_VALIDATORS, v.STUDENT_REQUIRED)
    row.setdefault("admission_date", date.today())
    row.setdefault("phone", None)
    row.setdefault("address", None)
    cols = ", ".join(row)
    marks = ", ".join(["%s"] * len(row))
    with cursor(commit=True) as cur:
        cur.execute(f"INSERT INTO students ({cols}) VALUES ({marks})", tuple(row.values()))
        return cur.lastrowid


def get_student(student_id):
    with cursor() as cur:
        cur.execute(f"SELECT {_COLUMNS} FROM students WHERE student_id = %s", (student_id,))
        row = cur.fetchone()
    if not row:
        raise SMSError(f"No student with ID {student_id}.")
    return row


def count_students():
    with cursor() as cur:
        cur.execute("SELECT COUNT(*) AS n FROM students")
        return cur.fetchone()["n"]


def list_students(page=1, per_page=10, order_by="student_id"):
    if order_by not in SORTABLE:          # whitelist: column names cannot be parameters
        raise SMSError(f"Cannot sort by '{order_by}'.")
    page = max(1, int(page))
    with cursor() as cur:
        cur.execute(f"SELECT {_COLUMNS} FROM students ORDER BY {order_by} LIMIT %s OFFSET %s",
                    (per_page, (page - 1) * per_page))
        return cur.fetchall()


def search_students(term):
    """Matches roll no, name (first, last or full) or email."""
    term = (term or "").strip()
    if not term:
        raise SMSError("Enter something to search for.")
    like = f"%{term}%"
    with cursor() as cur:
        cur.execute(
            f"SELECT {_COLUMNS} FROM students "
            "WHERE roll_no LIKE %s OR first_name LIKE %s OR last_name LIKE %s "
            "OR CONCAT(first_name, ' ', last_name) LIKE %s OR email LIKE %s "
            "ORDER BY last_name, first_name",
            (like, like, like, like, like))
        return cur.fetchall()


def update_student(student_id, changes):
    if not changes:
        raise SMSError("Nothing to update.")
    row = v.clean(changes, v.STUDENT_VALIDATORS, partial=True)
    get_student(student_id)                          # raises if missing
    sets = ", ".join(f"{col} = %s" for col in row)
    with cursor(commit=True) as cur:
        cur.execute(f"UPDATE students SET {sets} WHERE student_id = %s", (*row.values(), student_id))


def delete_student(student_id):
    """Also removes the student's enrollments (ON DELETE CASCADE)."""
    get_student(student_id)
    with cursor(commit=True) as cur:
        cur.execute("DELETE FROM students WHERE student_id = %s", (student_id,))
