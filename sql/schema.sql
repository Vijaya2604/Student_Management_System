-- =====================================================================
-- schema.sql  |  Student Management System  (MySQL 8 / MariaDB 10.5+)
-- Run automatically by:  python setup_db.py
-- Or manually:           CREATE DATABASE student_management;
--                        USE student_management;
--                        SOURCE sql/schema.sql;
-- Safe to run more than once (IF NOT EXISTS / OR REPLACE).
-- =====================================================================

CREATE TABLE IF NOT EXISTS users (
    user_id       INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS students (
    student_id     INT AUTO_INCREMENT PRIMARY KEY,
    roll_no        VARCHAR(20)  NOT NULL UNIQUE,
    first_name     VARCHAR(50)  NOT NULL,
    last_name      VARCHAR(50)  NOT NULL,
    email          VARCHAR(100) NOT NULL UNIQUE,
    phone          VARCHAR(15),
    dob            DATE         NOT NULL,
    gender         ENUM('M','F','O') NOT NULL,
    address        VARCHAR(255),
    admission_date DATE         NOT NULL,
    created_at     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_students_name (last_name, first_name)
);

CREATE TABLE IF NOT EXISTS courses (
    course_id   INT AUTO_INCREMENT PRIMARY KEY,
    course_code VARCHAR(10)  NOT NULL UNIQUE,
    course_name VARCHAR(100) NOT NULL,
    credits     TINYINT      NOT NULL,
    department  VARCHAR(50),
    CONSTRAINT chk_credits CHECK (credits BETWEEN 1 AND 10)
);

CREATE TABLE IF NOT EXISTS enrollments (
    enrollment_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id    INT NOT NULL,
    course_id     INT NOT NULL,
    enrolled_on   DATE NOT NULL,
    marks         DECIMAL(5,2) NULL,
    UNIQUE KEY uq_student_course (student_id, course_id),
    CONSTRAINT chk_marks CHECK (marks IS NULL OR (marks >= 0 AND marks <= 100)),
    CONSTRAINT fk_enr_student FOREIGN KEY (student_id) REFERENCES students (student_id) ON DELETE CASCADE,
    CONSTRAINT fk_enr_course  FOREIGN KEY (course_id)  REFERENCES courses  (course_id)  ON DELETE CASCADE
);

-- Results with the grade computed in one place (same scale as sms/grading.py)
CREATE OR REPLACE VIEW v_results AS
SELECT e.enrollment_id,
       e.student_id,
       s.roll_no,
       CONCAT(s.first_name, ' ', s.last_name) AS student_name,
       e.course_id,
       c.course_code,
       c.course_name,
       c.credits,
       e.enrolled_on,
       e.marks,
       CASE
           WHEN e.marks IS NULL THEN NULL
           WHEN e.marks >= 90 THEN 'A+'
           WHEN e.marks >= 80 THEN 'A'
           WHEN e.marks >= 70 THEN 'B'
           WHEN e.marks >= 60 THEN 'C'
           WHEN e.marks >= 50 THEN 'D'
           ELSE 'F'
       END AS grade
FROM enrollments e
JOIN students s ON s.student_id = e.student_id
JOIN courses  c ON c.course_id  = e.course_id;
