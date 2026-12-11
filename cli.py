"""Menu-driven console application."""
import getpass
import sys
from datetime import date

import mysql.connector

from . import auth, courses, enrollments, reports, students
from . import validators as v
from .errors import SMSError
from .ui import ask, confirm, heading, pause, print_table

STUDENT_COLS = [("ID", "student_id"), ("Roll No", "roll_no"), ("First name", "first_name"),
                ("Last name", "last_name"), ("Email", "email"), ("Phone", "phone"),
                ("DOB", "dob"), ("G", "gender")]
COURSE_COLS = [("ID", "course_id"), ("Code", "course_code"), ("Course name", "course_name"),
               ("Credits", "credits"), ("Department", "department")]


# ---------------------------------------------------------------- helpers
def menu(title, options):
    """options: list of (label, function). Loops until the user chooses 0."""
    while True:
        heading(title)
        for i, (label, _) in enumerate(options, 1):
            print(f"  {i}. {label}")
        print("  0. Back / Exit")
        choice = input("\n  Choose: ").strip()
        if choice == "0":
            return
        if not choice.isdigit() or not 1 <= int(choice) <= len(options):
            print("  ! Invalid choice.")
            continue
        try:
            options[int(choice) - 1][1]()
        except SMSError as err:
            print(f"  ! {err}")
        except mysql.connector.Error as err:
            print(f"  ! Database error: {err.msg}")
        pause()


def ask_id(label):
    return ask(label, lambda x: v.positive_int(x, label))


def student_form(current=None):
    cur = current or {}

    def field(label, key, validator, optional=False):
        d = cur.get(key)
        return ask(label, validator, default=None if d is None else str(d), optional=optional)

    return {
        "roll_no": field("Roll number", "roll_no", v.roll_no),
        "first_name": field("First name", "first_name", v.first_name),
        "last_name": field("Last name", "last_name", v.last_name),
        "email": field("Email", "email", v.email),
        "phone": field("Phone", "phone", v.phone, optional=True),
        "dob": str(field("Date of birth (YYYY-MM-DD)", "dob", v.dob)),
        "gender": field("Gender (M/F/O)", "gender", v.gender),
        "address": field("Address", "address", v.address, optional=True),
    }


# ---------------------------------------------------------------- students
def add_student():
    heading("Add student")
    new_id = students.add_student(student_form())
    print(f"\n  Student added with ID {new_id}.")


def view_students():
    page = 1
    total_pages = max(1, -(-students.count_students() // 10))
    while True:
        heading(f"All students (page {page} of {total_pages})")
        print_table(students.list_students(page), STUDENT_COLS)
        action = input("\n  [N]ext  [P]revious  [Q]uit: ").strip().lower()
        if action == "n" and page < total_pages:
            page += 1
        elif action == "p" and page > 1:
            page -= 1
        elif action == "q":
            return


def search_students():
    heading("Search students")
    term = input("  Roll no / name / email contains: ")
    print_table(students.search_students(term), STUDENT_COLS)


def view_student():
    heading("Student details")
    s = students.get_student(ask_id("Student ID"))
    for label, key in [("ID", "student_id"), ("Roll no", "roll_no"), ("Name", None),
                       ("Email", "email"), ("Phone", "phone"), ("Date of birth", "dob"),
                       ("Gender", "gender"), ("Address", "address"), ("Admitted", "admission_date")]:
        value = f"{s['first_name']} {s['last_name']}" if key is None else s[key]
        print(f"  {label:<14}: {value if value is not None else '-'}")


def update_student():
    heading("Update student  (Enter keeps the current value)")
    sid = ask_id("Student ID")
    current = students.get_student(sid)
    new = student_form(current)
    changes = {k: val for k, val in new.items() if str(val) != str(current[k])
               and not (val is None and current[k] is None)}
    if not changes:
        print("\n  No changes made.")
        return
    students.update_student(sid, changes)
    print(f"\n  Updated: {', '.join(changes)}.")


def delete_student():
    heading("Delete student")
    s = students.get_student(ask_id("Student ID"))
    if confirm(f"Delete {s['first_name']} {s['last_name']} ({s['roll_no']}) and all their enrolments?"):
        students.delete_student(s["student_id"])
        print("\n  Student deleted.")
    else:
        print("\n  Cancelled.")


# ---------------------------------------------------------------- courses
def course_form(current=None):
    cur = current or {}

    def field(label, key, validator, optional=False):
        d = cur.get(key)
        return ask(label, validator, default=None if d is None else str(d), optional=optional)

    return {
        "course_code": field("Course code (e.g. CS101)", "course_code", v.course_code),
        "course_name": field("Course name", "course_name", v.course_name),
        "credits": field("Credits (1-10)", "credits", v.credits),
        "department": field("Department", "department", v.department, optional=True),
    }


def add_course():
    heading("Add course")
    print(f"\n  Course added with ID {courses.add_course(course_form())}.")


def list_courses():
    heading("Courses")
    print_table(courses.list_courses(), COURSE_COLS)


def update_course():
    heading("Update course  (Enter keeps the current value)")
    cid = ask_id("Course ID")
    current = courses.get_course(cid)
    new = course_form(current)
    changes = {k: val for k, val in new.items() if str(val) != str(current[k])
               and not (val is None and current[k] is None)}
    if not changes:
        print("\n  No changes made.")
        return
    courses.update_course(cid, changes)
    print(f"\n  Updated: {', '.join(changes)}.")


def delete_course():
    heading("Delete course")
    c = courses.get_course(ask_id("Course ID"))
    if confirm(f"Delete {c['course_code']} - {c['course_name']} and all its enrolments?"):
        courses.delete_course(c["course_id"])
        print("\n  Course deleted.")
    else:
        print("\n  Cancelled.")


# ------------------------------------------------------------ enrolments
def enroll_student():
    heading("Enrol student in course")
    print_table(courses.list_courses(), COURSE_COLS)
    enrollments.enroll(ask_id("Student ID"), ask_id("Course ID"))
    print("\n  Enrolled successfully.")


def remove_enrollment():
    heading("Remove enrolment")
    enrollments.unenroll(ask_id("Student ID"), ask_id("Course ID"))
    print("\n  Enrolment removed.")


def enter_marks():
    heading("Enter / update marks")
    sid = ask_id("Student ID")
    print_table(enrollments.courses_of_student(sid),
                [("Course ID", "course_id"), ("Code", "course_code"), ("Name", "course_name"),
                 ("Marks", "marks"), ("Grade", "grade")])
    enrollments.set_marks(sid, ask_id("Course ID"), ask("Marks (0-100)", v.marks))
    print("\n  Marks saved.")


def student_courses():
    heading("Courses of a student")
    sid = ask_id("Student ID")
    print_table(enrollments.courses_of_student(sid),
                [("Code", "course_code"), ("Course", "course_name"), ("Credits", "credits"),
                 ("Enrolled on", "enrolled_on"), ("Marks", "marks"), ("Grade", "grade")])


def course_students():
    heading("Students in a course")
    cid = ask_id("Course ID")
    print_table(enrollments.students_in_course(cid),
                [("Student ID", "student_id"), ("Roll No", "roll_no"), ("Name", "student_name"),
                 ("Marks", "marks"), ("Grade", "grade")])


# --------------------------------------------------------------- reports
def dashboard():
    heading("Dashboard")
    d = reports.dashboard_counts()
    print(f"  Students     : {d['students']}")
    print(f"  Courses      : {d['courses']}")
    print(f"  Enrolments   : {d['enrollments']}")
    print(f"  Average marks: {d['average_marks'] if d['average_marks'] is not None else '-'}")
    print("\n  Students by gender:")
    print_table(reports.students_by_gender(), [("Gender", "gender"), ("Students", "students")])


def report_card():
    sid = ask_id("Student ID")
    student, rows, summary = reports.report_card(sid)
    heading(f"Report card - {student['first_name']} {student['last_name']} ({student['roll_no']})")
    print_table(rows, [("Code", "course_code"), ("Course", "course_name"), ("Credits", "credits"),
                       ("Marks", "marks"), ("Grade", "grade")])
    if summary["average"] is None:
        print("  No marks recorded yet.")
        return
    print(f"  Weighted average : {summary['average']}  (credits graded: {summary['credits_graded']})")
    print(f"  Overall grade    : {summary['overall_grade']}")
    print(f"  Result           : {summary['result']}")


def top_students():
    heading("Top students (credit-weighted average)")
    n = ask("How many", v.positive_int, default="5")
    print_table(reports.top_students(int(n)), [("Roll No", "roll_no"), ("Name", "name"),
                                              ("Average", "average"), ("Courses", "graded_courses")])


def course_stats():
    heading("Course statistics")
    print_table(reports.course_stats(),
                [("Code", "course_code"), ("Course", "course_name"), ("Enrolled", "enrolled"),
                 ("Graded", "graded"), ("Avg", "average"), ("High", "highest"),
                 ("Low", "lowest"), ("Pass %", "pass_rate")])


def grade_distribution():
    heading("Grade distribution")
    print_table(reports.grade_distribution(), [("Grade", "grade"), ("Count", "students")])


def export_students():
    path = f"exports/students_{date.today()}.csv"
    print(f"\n  Exported {reports.export_students_csv(path)} students to {path}")


def export_results():
    path = f"exports/results_{date.today()}.csv"
    print(f"\n  Exported {reports.export_results_csv(path)} result rows to {path}")


# --------------------------------------------------------------- account
def change_password(username):
    heading("Change password")
    old = getpass.getpass("  Current password: ")
    new = getpass.getpass("  New password (min 6 chars): ")
    if new != getpass.getpass("  Repeat new password: "):
        raise SMSError("Passwords do not match.")
    auth.change_password(username, old, new)
    print("\n  Password changed.")


# ------------------------------------------------------------------ main
def login():
    heading("Student Management System - Login")
    for attempt in range(3):
        username = input("  Username: ").strip()
        password = getpass.getpass("  Password: ")
        if auth.login(username, password):
            return username
        print(f"  ! Wrong username or password ({2 - attempt} attempt(s) left).")
    return None


def main():
    try:
        username = login()
    except SMSError as err:
        print(f"\n  ! {err}\n  Did you run:  python setup_db.py ?")
        sys.exit(1)
    if not username:
        print("\n  Too many failed attempts. Goodbye.")
        sys.exit(1)
    if auth.verify_password(auth.DEFAULT_PASSWORD, _stored_hash(username)):
        print("\n  Note: you are using the default password. Please change it (Account menu).")

    menu(f"MAIN MENU  (logged in as {username})", [
        ("Students", lambda: menu("STUDENTS", [
            ("Add student", add_student), ("View all students", view_students),
            ("Search students", search_students), ("View one student", view_student),
            ("Update student", update_student), ("Delete student", delete_student)])),
        ("Courses", lambda: menu("COURSES", [
            ("Add course", add_course), ("List courses", list_courses),
            ("Update course", update_course), ("Delete course", delete_course)])),
        ("Enrolments & marks", lambda: menu("ENROLMENTS & MARKS", [
            ("Enrol student in course", enroll_student), ("Remove enrolment", remove_enrollment),
            ("Enter / update marks", enter_marks), ("Courses of a student", student_courses),
            ("Students in a course", course_students)])),
        ("Reports", lambda: menu("REPORTS", [
            ("Dashboard", dashboard), ("Student report card", report_card),
            ("Top students", top_students), ("Course statistics", course_stats),
            ("Grade distribution", grade_distribution),
            ("Export students to CSV", export_students), ("Export results to CSV", export_results)])),
        ("Account: change password", lambda: change_password(username)),
    ])
    print("\n  Goodbye!")


def _stored_hash(username):
    from .db import cursor
    with cursor() as cur:
        cur.execute("SELECT password_hash FROM users WHERE username = %s", (username,))
        return cur.fetchone()["password_hash"]
