"""Sample data so you can try every feature straight away (python setup_db.py --seed)."""
import random

from . import courses, enrollments, students

COURSES = [
    ("CS101", "Programming in Python", 4, "Computer Science"),
    ("CS102", "Database Management Systems", 4, "Computer Science"),
    ("CS103", "Data Structures", 4, "Computer Science"),
    ("CS104", "Web Development", 3, "Computer Science"),
    ("MA101", "Discrete Mathematics", 3, "Mathematics"),
    ("EN101", "Communication Skills", 2, "Humanities"),
]
NAMES = [
    ("Aarav", "Sharma", "M"), ("Diya", "Patel", "F"), ("Vihaan", "Reddy", "M"),
    ("Ananya", "Iyer", "F"), ("Arjun", "Nair", "M"), ("Isha", "Gupta", "F"),
    ("Rohan", "Mehta", "M"), ("Kavya", "Rao", "F"), ("Karthik", "Kumar", "M"),
    ("Meera", "Singh", "F"), ("Siddharth", "Das", "M"), ("Priya", "Menon", "F"),
]


def run():
    rng = random.Random(42)                       # same data every time
    course_ids = [courses.add_course(dict(course_code=c, course_name=n, credits=cr, department=d))
                  for c, n, cr, d in COURSES]
    for i, (first, last, gender) in enumerate(NAMES, 1):
        sid = students.add_student(dict(
            roll_no=f"MCA24{i:03d}", first_name=first, last_name=last,
            email=f"{first}.{last}@example.com", phone=f"98765{43210 + i}",
            dob=f"200{rng.randint(0, 3)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}",
            gender=gender, address=f"{rng.randint(1, 99)}, MG Road, Bengaluru",
            admission_date="2024-07-15"))
        for cid in rng.sample(course_ids, 4):
            enrollments.enroll(sid, cid)
            if rng.random() < 0.85:                # a few courses stay ungraded
                enrollments.set_marks(sid, cid, rng.randint(38, 98))
