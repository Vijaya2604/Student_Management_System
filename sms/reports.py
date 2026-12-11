"""Reports and CSV exports."""
import csv
from pathlib import Path

from .db import cursor
from .errors import SMSError
from .grading import PASS_MARK, grade_for
from .students import get_student


def dashboard_counts():
    with cursor() as cur:
        cur.execute("SELECT (SELECT COUNT(*) FROM students)    AS students, "
                    "       (SELECT COUNT(*) FROM courses)     AS courses, "
                    "       (SELECT COUNT(*) FROM enrollments) AS enrollments, "
                    "       (SELECT ROUND(AVG(marks), 2) FROM enrollments) AS average_marks")
        return cur.fetchone()


def report_card(student_id):
    """Returns (student, rows, summary). Average is weighted by course credits."""
    student = get_student(student_id)
    with cursor() as cur:
        cur.execute("SELECT course_code, course_name, credits, marks, grade FROM v_results "
                    "WHERE student_id = %s ORDER BY course_code", (student_id,))
        rows = cur.fetchall()
    graded = [r for r in rows if r["marks"] is not None]
    credits = sum(r["credits"] for r in graded)
    average = round(sum(float(r["marks"]) * r["credits"] for r in graded) / credits, 2) if credits else None
    summary = {
        "courses": len(rows),
        "graded": len(graded),
        "credits_graded": credits,
        "average": average,
        "overall_grade": grade_for(average),
        "result": None if average is None else
                  ("PASS" if all(float(r["marks"]) >= PASS_MARK for r in graded) else "FAIL"),
    }
    return student, rows, summary


def top_students(limit=5):
    with cursor() as cur:
        cur.execute(
            "SELECT s.student_id, s.roll_no, CONCAT(s.first_name, ' ', s.last_name) AS name, "
            "       ROUND(SUM(e.marks * c.credits) / SUM(c.credits), 2) AS average, "
            "       COUNT(e.marks) AS graded_courses "
            "FROM students s "
            "JOIN enrollments e ON e.student_id = s.student_id "
            "JOIN courses c ON c.course_id = e.course_id "
            "WHERE e.marks IS NOT NULL "
            "GROUP BY s.student_id, s.roll_no, s.first_name, s.last_name "
            "ORDER BY average DESC, s.roll_no LIMIT %s", (limit,))
        return cur.fetchall()


def course_stats():
    with cursor() as cur:
        cur.execute(
            "SELECT c.course_code, c.course_name, COUNT(e.enrollment_id) AS enrolled, "
            "       COUNT(e.marks) AS graded, ROUND(AVG(e.marks), 2) AS average, "
            "       MAX(e.marks) AS highest, MIN(e.marks) AS lowest, "
            "       COALESCE(SUM(e.marks >= %s), 0) AS passed "
            "FROM courses c LEFT JOIN enrollments e ON e.course_id = c.course_id "
            "GROUP BY c.course_id, c.course_code, c.course_name ORDER BY c.course_code",
            (PASS_MARK,))
        rows = cur.fetchall()
    for r in rows:
        r["pass_rate"] = round(100 * int(r["passed"]) / r["graded"], 1) if r["graded"] else None
    return rows


def grade_distribution():
    with cursor() as cur:
        cur.execute("SELECT grade, COUNT(*) AS students FROM v_results "
                    "WHERE grade IS NOT NULL GROUP BY grade ORDER BY MIN(100 - marks)")
        return cur.fetchall()


def students_by_gender():
    with cursor() as cur:
        cur.execute("SELECT gender, COUNT(*) AS students FROM students GROUP BY gender ORDER BY gender")
        return cur.fetchall()


def _export(path, query):
    path = Path(path)
    with cursor() as cur:
        cur.execute(query)
        rows = cur.fetchall()
        headers = [d[0] for d in cur.description]
    if not rows:
        raise SMSError("There is no data to export.")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for r in rows:
            writer.writerow([r[h] for h in headers])
    return len(rows)


def export_students_csv(path):
    return _export(path, "SELECT student_id, roll_no, first_name, last_name, email, phone, dob, "
                         "gender, address, admission_date FROM students ORDER BY roll_no")


def export_results_csv(path):
    return _export(path, "SELECT roll_no, student_name, course_code, course_name, credits, marks, grade "
                         "FROM v_results ORDER BY roll_no, course_code")
