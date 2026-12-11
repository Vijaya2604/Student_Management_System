# 🎓 Student Management System

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8.0-4479A1?logo=mysql&logoColor=white)
![Tests](https://img.shields.io/badge/tests-32%20passing-2EA44F)
![License](https://img.shields.io/badge/license-MIT-blue)

A menu-driven console application built with **Python and MySQL** to manage students, courses,
enrolments and marks. It includes secure staff login, credit-weighted report cards, SQL-based
statistics and CSV export.

## 🤝 How this project was built

This project was built with the help of an AI assistant (Claude). I then ran it, read through every
module, tested it against a real MySQL database and extended it myself. The sections
"What I learned" and "My own additions" below describe my part.

## 📸 Screenshots

> Take these screenshots from your own terminal after running `python setup_db.py --seed`,
> save them in `docs/screenshots/` with these names, and they will show up here.

| Main menu | Report card |
|---|---|
| ![Main menu](docs/screenshots/main-menu.png) | ![Report card](docs/screenshots/report-card.png) |

| Dashboard | Course statistics |
|---|---|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Course statistics](docs/screenshots/course-stats.png) |

## ✨ Features

| Area | What you can do |
|---|---|
| **Login** | Staff login with salted PBKDF2 password hashing, 3 attempts, change password |
| **Students** | Add, view (paginated), search by roll no / name / email, update, delete |
| **Courses** | Add, list, update, delete (credits 1-10) |
| **Enrolments** | Enrol / remove students, enter marks (0-100), automatic grades |
| **Reports** | Dashboard, report card, top students, course statistics, grade distribution |
| **Export** | Students and results to CSV |
| **Safety** | Input validation, parameterised SQL (no SQL injection), duplicate checks, database CHECK and foreign-key rules, delete confirmation |

## 🧰 Tech stack
Python 3 · MySQL 8 (MariaDB also works) · `mysql-connector-python` · `unittest`

## 🚀 Quick start

```bash
# 1. clone
git clone https://github.com/<your-username>/student-management-system.git
cd student-management-system

# 2. install the MySQL connector
pip install -r requirements.txt

# 3. add your MySQL login (never commit this file)
cp .env.example .env          # Windows: copy .env.example .env
#    then edit .env and set DB_PASSWORD

# 4. create the database with sample data
python setup_db.py --seed

# 5. run
python main.py
```

**Demo login:** `admin` / `admin123` (change it from *Account → change password*).

`python setup_db.py` is safe to re-run. `python setup_db.py --reset` drops the database and starts fresh.

## 🖥️ Sample output

```
============================================================
  MAIN MENU  (logged in as admin)
============================================================
  1. Students
  2. Courses
  3. Enrolments & marks
  4. Reports
  5. Account: change password
  0. Back / Exit
```

```
Report card - Aarav Sharma (MCA24001)
+-------+-----------------------------+---------+-------+-------+
| Code  | Course                      | Credits | Marks | Grade |
+-------+-----------------------------+---------+-------+-------+
| CS102 | Database Management Systems | 4       | 85.00 | A     |
| CS103 | Data Structures             | 4       | 43.00 | F     |
| EN101 | Communication Skills        | 2       | -     | -     |
| MA101 | Discrete Mathematics        | 3       | 65.00 | C     |
+-------+-----------------------------+---------+-------+-------+
  Weighted average : 64.27  (credits graded: 11)
  Overall grade    : C
  Result           : FAIL
```

## 🗂️ Project structure

```
student-management-system/
├── main.py              # start the app
├── setup_db.py          # create database, tables, admin user (+ sample data)
├── requirements.txt
├── .env.example         # copy to .env and add your MySQL password
├── sql/schema.sql       # tables, constraints, v_results view
├── sms/
│   ├── config.py        # reads .env
│   ├── db.py            # connection + friendly error messages
│   ├── validators.py    # all input checks
│   ├── auth.py          # login and password hashing
│   ├── students.py      # student CRUD, search, pagination
│   ├── courses.py       # course CRUD
│   ├── enrollments.py   # enrolments and marks
│   ├── reports.py       # report card, statistics, CSV export
│   ├── grading.py       # grade scale
│   ├── seed.py          # sample data
│   ├── ui.py            # tables and prompts
│   └── cli.py           # menus
├── tests/test_sms.py    # 32 integration tests
└── docs/screenshots/    # README images
```

## 🗄️ Database design

```
students (1) ──< enrollments >── (1) courses          users (staff logins)
```

* `enrollments` stores the marks; `UNIQUE(student_id, course_id)` prevents double enrolment.
* Deleting a student or a course cascades to its enrolments (`ON DELETE CASCADE`).
* `CHECK (marks BETWEEN 0 AND 100)` is enforced by the database itself, not only by Python.
* The view `v_results` joins the three tables and calculates the grade.

| Marks | Grade |
|---|---|
| 90-100 | A+ |
| 80-89 | A |
| 70-79 | B |
| 60-69 | C |
| 50-59 | D |
| below 50 | F |

The report-card average is weighted by course credits. The result is **PASS** only if every graded course is 50 or above.

## 🧪 Run the tests

```bash
python -m unittest discover -s tests -v
```

The tests use a separate database called `sms_test` (created and wiped automatically), so your real data is never touched. The MySQL user needs permission to create databases.

## 🔧 Troubleshooting

| Problem | Fix |
|---|---|
| `Cannot connect to MySQL` | Start the MySQL server and check host, user and password in `.env` |
| `Access denied for user` | Wrong `DB_USER` or `DB_PASSWORD` in `.env` |
| `ModuleNotFoundError: mysql` | `pip install -r requirements.txt` |
| `caching_sha2_password` error | `pip install --upgrade mysql-connector-python` |
| Password is visible while typing in an IDE console | Run from a normal terminal; IDE consoles cannot hide input |

## 📚 What I learned

* Connecting Python to MySQL with `mysql-connector-python` and using **parameterised queries** (`%s`) to prevent SQL injection.
* Designing a relational schema: primary keys, `UNIQUE` constraints, foreign keys, `ON DELETE CASCADE`, `CHECK` constraints and a SQL **view** (`v_results`).
* Storing passwords safely: salted **PBKDF2** hashing instead of plain text.
* Separating code into layers (database, validation, business logic, console UI) so each part can be tested on its own.
* Writing **integration tests** with `unittest` that run against a real database.
* Using SQL aggregates and joins (`AVG`, `MAX`, `COUNT`, `GROUP BY`, `LEFT JOIN`) for reports.

## 🛠️ My own additions

> Replace these examples with the changes you really make. Keep only what is true.

- [ ] Added an attendance table and an attendance report
- [ ] Added a new report: students who failed any course
- [ ] Changed the grade scale or pass mark and updated the tests
- [ ] Built a Flask or Tkinter front end

## 🔮 Future improvements
Attendance tracking · fee management · Tkinter or Flask front end · separate admin and teacher roles · semesters and GPA · PDF report cards

## 📄 License
Released under the [MIT License](LICENSE).
