"""Integration tests - they run against a REAL MySQL/MariaDB database called
'sms_test' (created and wiped automatically; your real data is never touched).

    python -m unittest discover -s tests -v
"""
import os
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

os.environ["DB_NAME"] = "sms_test"                      # must happen before sms is used
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from setup_db import init_database                      # noqa: E402
from sms import auth, courses, enrollments, reports, students      # noqa: E402
from sms.db import cursor                               # noqa: E402
from sms.errors import SMSError                         # noqa: E402
from sms.grading import grade_for                       # noqa: E402


def student(**kw):
    base = dict(roll_no="R001", first_name="aarav", last_name="sharma", email="Aarav@Example.com",
                dob="2003-05-14", gender="m")
    base.update(kw)
    return base


def course(**kw):
    base = dict(course_code="cs101", course_name="Python", credits=4, department="CS")
    base.update(kw)
    return base


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_database(reset=True, quiet=True)

    def setUp(self):
        with cursor(commit=True) as cur:
            cur.execute("DELETE FROM enrollments")
            cur.execute("DELETE FROM students")
            cur.execute("DELETE FROM courses")


class TestStudents(Base):
    def test_add_and_get_normalises_input(self):
        sid = students.add_student(student())
        s = students.get_student(sid)
        self.assertEqual((s["roll_no"], s["first_name"], s["last_name"]), ("R001", "Aarav", "Sharma"))
        self.assertEqual(s["email"], "aarav@example.com")
        self.assertEqual(s["gender"], "M")
        self.assertEqual(s["admission_date"], date.today())

    def test_duplicate_roll_and_email_rejected(self):
        students.add_student(student())
        with self.assertRaisesRegex(SMSError, "already exists"):
            students.add_student(student(email="other@example.com"))
        with self.assertRaisesRegex(SMSError, "already exists"):
            students.add_student(student(roll_no="R002"))

    def test_validation_errors(self):
        bad = [dict(email="not-an-email"), dict(gender="X"), dict(dob="14-05-2003"),
               dict(dob="2030-01-01"), dict(phone="123"), dict(first_name="R2D2"),
               dict(roll_no=""), dict(admission_date="2999-01-01")]
        for change in bad:
            with self.subTest(change=change), self.assertRaises(SMSError):
                students.add_student(student(**change))

    def test_missing_required_field(self):
        data = student()
        del data["email"]
        with self.assertRaisesRegex(SMSError, "required"):
            students.add_student(data)

    def test_unknown_field_rejected(self):
        with self.assertRaisesRegex(SMSError, "Unknown field"):
            students.add_student(student(hacker="x"))

    def test_update_and_missing(self):
        sid = students.add_student(student())
        students.update_student(sid, {"phone": "9876543210", "last_name": "verma"})
        s = students.get_student(sid)
        self.assertEqual((s["phone"], s["last_name"]), ("9876543210", "Verma"))
        with self.assertRaises(SMSError):
            students.update_student(9999, {"phone": "9876543210"})
        with self.assertRaises(SMSError):
            students.update_student(sid, {})

    def test_update_to_duplicate_email_rejected(self):
        students.add_student(student())
        sid2 = students.add_student(student(roll_no="R002", email="b@example.com"))
        with self.assertRaisesRegex(SMSError, "already exists"):
            students.update_student(sid2, {"email": "aarav@example.com"})

    def test_search(self):
        students.add_student(student())
        students.add_student(student(roll_no="R002", first_name="diya", last_name="patel",
                                     email="diya@example.com"))
        self.assertEqual(len(students.search_students("patel")), 1)
        self.assertEqual(len(students.search_students("Aarav Sharma")), 1)
        self.assertEqual(len(students.search_students("example.com")), 2)
        self.assertEqual(students.search_students("zzz"), [])
        with self.assertRaises(SMSError):
            students.search_students("   ")

    def test_sql_injection_is_harmless(self):
        students.add_student(student())
        self.assertEqual(students.search_students("' OR '1'='1"), [])
        self.assertEqual(students.count_students(), 1)

    def test_pagination_and_sorting(self):
        for i in range(25):
            students.add_student(student(roll_no=f"R{i:03d}", email=f"s{i}@example.com"))
        self.assertEqual(len(students.list_students(page=1, per_page=10)), 10)
        self.assertEqual(len(students.list_students(page=3, per_page=10)), 5)
        self.assertEqual(students.list_students(page=1, per_page=1, order_by="roll_no")[0]["roll_no"], "R000")
        with self.assertRaises(SMSError):
            students.list_students(order_by="1; DROP TABLE students")

    def test_delete_cascades_enrollments(self):
        sid = students.add_student(student())
        cid = courses.add_course(course())
        enrollments.enroll(sid, cid)
        students.delete_student(sid)
        self.assertEqual(students.count_students(), 0)
        self.assertEqual(enrollments.students_in_course(cid), [])
        with self.assertRaises(SMSError):
            students.get_student(sid)


class TestCourses(Base):
    def test_crud(self):
        cid = courses.add_course(course())
        c = courses.get_course(cid)
        self.assertEqual((c["course_code"], c["credits"]), ("CS101", 4))
        courses.update_course(cid, {"credits": 3, "course_name": "Python Basics"})
        self.assertEqual(courses.get_course(cid)["credits"], 3)
        self.assertEqual(len(courses.list_courses()), 1)
        courses.delete_course(cid)
        self.assertEqual(courses.list_courses(), [])

    def test_validation_and_duplicates(self):
        courses.add_course(course())
        with self.assertRaisesRegex(SMSError, "already exists"):
            courses.add_course(course())
        for bad in (dict(credits=0), dict(credits=11), dict(credits="x"), dict(course_code="!")):
            with self.subTest(bad=bad), self.assertRaises(SMSError):
                courses.add_course(course(**{"course_code": "CS999", **bad}))

    def test_database_check_constraint_blocks_bad_marks(self):
        sid = students.add_student(student())
        cid = courses.add_course(course())
        enrollments.enroll(sid, cid)
        with self.assertRaises(SMSError):                 # bypass python validation on purpose
            with cursor(commit=True) as cur:
                cur.execute("UPDATE enrollments SET marks = 150")


class TestEnrollmentsAndMarks(Base):
    def setUp(self):
        super().setUp()
        self.sid = students.add_student(student())
        self.cid = courses.add_course(course())

    def test_enroll_twice_rejected(self):
        enrollments.enroll(self.sid, self.cid)
        with self.assertRaisesRegex(SMSError, "already enrolled"):
            enrollments.enroll(self.sid, self.cid)

    def test_enroll_unknown_ids(self):
        with self.assertRaises(SMSError):
            enrollments.enroll(9999, self.cid)
        with self.assertRaises(SMSError):
            enrollments.enroll(self.sid, 9999)

    def test_marks_and_grades(self):
        enrollments.enroll(self.sid, self.cid)
        for marks, grade in [(95, "A+"), (90, "A+"), (85, "A"), (72.5, "B"), (60, "C"),
                             (50, "D"), (49.99, "F"), (0, "F")]:
            enrollments.set_marks(self.sid, self.cid, marks)
            row = enrollments.courses_of_student(self.sid)[0]
            self.assertEqual(row["grade"], grade, marks)              # SQL view
            self.assertEqual(grade_for(marks), grade, marks)          # python twin

    def test_set_same_marks_twice_is_not_an_error(self):
        enrollments.enroll(self.sid, self.cid)
        enrollments.set_marks(self.sid, self.cid, 70)
        enrollments.set_marks(self.sid, self.cid, 70)

    def test_invalid_marks_and_not_enrolled(self):
        enrollments.enroll(self.sid, self.cid)
        for bad in (-1, 101, "abc"):
            with self.subTest(bad=bad), self.assertRaises(SMSError):
                enrollments.set_marks(self.sid, self.cid, bad)
        cid2 = courses.add_course(course(course_code="MA101"))
        with self.assertRaisesRegex(SMSError, "not enrolled"):
            enrollments.set_marks(self.sid, cid2, 50)

    def test_unenroll(self):
        enrollments.enroll(self.sid, self.cid)
        enrollments.unenroll(self.sid, self.cid)
        self.assertEqual(enrollments.courses_of_student(self.sid), [])
        with self.assertRaises(SMSError):
            enrollments.unenroll(self.sid, self.cid)


class TestReports(Base):
    def setUp(self):
        super().setUp()
        # student A: CS101 (4 cr) 80, MA101 (2 cr) 50  -> (320 + 100) / 6 = 70.0
        # student B: CS101 90 only                      -> 90.0
        self.a = students.add_student(student())
        self.b = students.add_student(student(roll_no="R002", email="b@example.com", first_name="Diya"))
        self.cs = courses.add_course(course())
        self.ma = courses.add_course(course(course_code="MA101", course_name="Maths", credits=2))
        for sid, cid, m in [(self.a, self.cs, 80), (self.a, self.ma, 50), (self.b, self.cs, 90)]:
            enrollments.enroll(sid, cid)
            enrollments.set_marks(sid, cid, m)

    def test_report_card_weighted_average(self):
        _, rows, summary = reports.report_card(self.a)
        self.assertEqual(len(rows), 2)
        self.assertEqual(summary["average"], 70.0)
        self.assertEqual(summary["overall_grade"], "B")
        self.assertEqual(summary["result"], "PASS")

    def test_report_card_fail_when_one_course_below_pass_mark(self):
        enrollments.set_marks(self.a, self.ma, 49)
        self.assertEqual(reports.report_card(self.a)[2]["result"], "FAIL")

    def test_report_card_without_marks(self):
        sid = students.add_student(student(roll_no="R003", email="c@example.com"))
        enrollments.enroll(sid, self.cs)
        _, _, summary = reports.report_card(sid)
        self.assertIsNone(summary["average"])
        self.assertIsNone(summary["result"])

    def test_top_students(self):
        top = reports.top_students(5)
        self.assertEqual([t["roll_no"] for t in top], ["R002", "R001"])
        self.assertEqual(float(top[0]["average"]), 90.0)
        self.assertEqual(len(reports.top_students(1)), 1)

    def test_course_stats(self):
        stats = {r["course_code"]: r for r in reports.course_stats()}
        cs = stats["CS101"]
        self.assertEqual((cs["enrolled"], cs["graded"]), (2, 2))
        self.assertEqual(float(cs["average"]), 85.0)
        self.assertEqual(float(cs["highest"]), 90.0)
        self.assertEqual(cs["pass_rate"], 100.0)
        self.assertEqual(stats["MA101"]["pass_rate"], 100.0)

    def test_dashboard_and_distribution(self):
        d = reports.dashboard_counts()
        self.assertEqual((d["students"], d["courses"], d["enrollments"]), (2, 2, 3))
        dist = {r["grade"]: r["students"] for r in reports.grade_distribution()}
        self.assertEqual(dist, {"A+": 1, "A": 1, "D": 1})

    def test_csv_exports(self):
        with tempfile.TemporaryDirectory() as tmp:
            n = reports.export_students_csv(Path(tmp) / "s.csv")
            m = reports.export_results_csv(Path(tmp) / "sub" / "r.csv")
            self.assertEqual((n, m), (2, 3))
            self.assertTrue((Path(tmp) / "sub" / "r.csv").read_text().startswith("roll_no,student_name"))

    def test_export_empty_raises(self):
        with cursor(commit=True) as cur:
            cur.execute("DELETE FROM students")
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(SMSError):
            reports.export_students_csv(Path(tmp) / "s.csv")


class TestAuth(Base):
    def test_default_admin_and_login(self):
        self.assertTrue(auth.login("admin", "admin123"))
        self.assertFalse(auth.login("admin", "wrong"))
        self.assertFalse(auth.login("nobody", "admin123"))
        self.assertFalse(auth.ensure_default_admin())          # already exists

    def test_password_is_hashed_and_salted(self):
        with cursor() as cur:
            cur.execute("SELECT password_hash FROM users WHERE username='admin'")
            stored = cur.fetchone()["password_hash"]
        self.assertNotIn("admin123", stored)
        self.assertNotEqual(auth.hash_password("same"), auth.hash_password("same"))

    def test_change_password(self):
        auth.create_user("teacher", "secret1")
        auth.change_password("teacher", "secret1", "newsecret")
        self.assertTrue(auth.login("teacher", "newsecret"))
        self.assertFalse(auth.login("teacher", "secret1"))
        with self.assertRaises(SMSError):
            auth.change_password("teacher", "WRONG", "another1")
        with self.assertRaises(SMSError):
            auth.change_password("teacher", "newsecret", "123")

    def test_duplicate_username(self):
        with self.assertRaisesRegex(SMSError, "already exists"):
            auth.create_user("admin", "whatever1")


if __name__ == "__main__":
    unittest.main()
