"""Course CRUD."""
from . import validators as v
from .db import cursor
from .errors import SMSError

_COLUMNS = "course_id, course_code, course_name, credits, department"


def add_course(data):
    row = v.clean(data, v.COURSE_VALIDATORS, v.COURSE_REQUIRED)
    row.setdefault("department", None)
    cols = ", ".join(row)
    marks = ", ".join(["%s"] * len(row))
    with cursor(commit=True) as cur:
        cur.execute(f"INSERT INTO courses ({cols}) VALUES ({marks})", tuple(row.values()))
        return cur.lastrowid


def get_course(course_id):
    with cursor() as cur:
        cur.execute(f"SELECT {_COLUMNS} FROM courses WHERE course_id = %s", (course_id,))
        row = cur.fetchone()
    if not row:
        raise SMSError(f"No course with ID {course_id}.")
    return row


def list_courses():
    with cursor() as cur:
        cur.execute(f"SELECT {_COLUMNS} FROM courses ORDER BY course_code")
        return cur.fetchall()


def update_course(course_id, changes):
    if not changes:
        raise SMSError("Nothing to update.")
    row = v.clean(changes, v.COURSE_VALIDATORS, partial=True)
    get_course(course_id)
    sets = ", ".join(f"{col} = %s" for col in row)
    with cursor(commit=True) as cur:
        cur.execute(f"UPDATE courses SET {sets} WHERE course_id = %s", (*row.values(), course_id))


def delete_course(course_id):
    """Also removes every enrollment in the course (ON DELETE CASCADE)."""
    get_course(course_id)
    with cursor(commit=True) as cur:
        cur.execute("DELETE FROM courses WHERE course_id = %s", (course_id,))
