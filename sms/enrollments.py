"""Enrol students in courses and record marks."""
from datetime import date

from . import validators as v
from .courses import get_course
from .db import cursor
from .errors import SMSError
from .students import get_student


def enroll(student_id, course_id):
    student, course = get_student(student_id), get_course(course_id)
    with cursor(commit=True) as cur:
        cur.execute("SELECT 1 FROM enrollments WHERE student_id = %s AND course_id = %s",
                    (student_id, course_id))
        if cur.fetchone():
            raise SMSError(f"{student['first_name']} is already enrolled in {course['course_code']}.")
        cur.execute("INSERT INTO enrollments (student_id, course_id, enrolled_on) VALUES (%s, %s, %s)",
                    (student_id, course_id, date.today()))
        return cur.lastrowid


def unenroll(student_id, course_id):
    with cursor(commit=True) as cur:
        cur.execute("DELETE FROM enrollments WHERE student_id = %s AND course_id = %s",
                    (student_id, course_id))
        if cur.rowcount == 0:
            raise SMSError("That student is not enrolled in that course.")


def set_marks(student_id, course_id, marks):
    marks = v.marks(marks)
    with cursor(commit=True) as cur:
        cur.execute("UPDATE enrollments SET marks = %s WHERE student_id = %s AND course_id = %s",
                    (marks, student_id, course_id))
        if cur.rowcount == 0:
            # rowcount is 0 both for 'no such enrolment' and 'same marks as before'
            cur.execute("SELECT 1 FROM enrollments WHERE student_id = %s AND course_id = %s",
                        (student_id, course_id))
            if not cur.fetchone():
                raise SMSError("That student is not enrolled in that course.")


def courses_of_student(student_id):
    get_student(student_id)
    with cursor() as cur:
        cur.execute("SELECT course_id, course_code, course_name, credits, enrolled_on, marks, grade "
                    "FROM v_results WHERE student_id = %s ORDER BY course_code", (student_id,))
        return cur.fetchall()


def students_in_course(course_id):
    get_course(course_id)
    with cursor() as cur:
        cur.execute("SELECT student_id, roll_no, student_name, enrolled_on, marks, grade "
                    "FROM v_results WHERE course_id = %s ORDER BY roll_no", (course_id,))
        return cur.fetchall()
