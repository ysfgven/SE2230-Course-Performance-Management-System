USE course_performance_final;

-- Phase 2 normalization case study.
-- Run after 02_data.sql. It builds one flat table (9 columns, 20 rows),
-- splits it into 5 BCNF tables with INSERT ... SELECT DISTINCT and
-- joins them back to check that nothing was lost or added.

DROP TABLE IF EXISTS Norm_Enrollment;
DROP TABLE IF EXISTS Norm_Offering;
DROP TABLE IF EXISTS Norm_Course;
DROP TABLE IF EXISTS Norm_Department;
DROP TABLE IF EXISTS Norm_Student;
DROP TABLE IF EXISTS Normalization_Flat;

CREATE TABLE IF NOT EXISTS Normalization_Flat (
    student_id INT NOT NULL,
    student_number VARCHAR(20) NOT NULL,
    student_name VARCHAR(120) NOT NULL,
    offering_id INT NOT NULL,
    course_code VARCHAR(20) NOT NULL,
    course_name VARCHAR(150) NOT NULL,
    department_id INT NOT NULL,
    department_name VARCHAR(100) NOT NULL,
    enrollment_date DATE NOT NULL
);

INSERT INTO Normalization_Flat
(student_id, student_number, student_name,
 offering_id, course_code, course_name,
 department_id, department_name, enrollment_date)
SELECT
    s.user_id,
    s.student_number,
    CONCAT(u.first_name, ' ', u.last_name),
    co.offering_id,
    c.course_code,
    c.course_name,
    d.department_id,
    d.department_name,
    e.enrollment_date
FROM Enrollment e
JOIN Student s ON e.student_id = s.user_id
JOIN `User` u ON s.user_id = u.user_id
JOIN CourseOffering co ON e.offering_id = co.offering_id
JOIN Course c ON co.course_id = c.course_id
JOIN Department d ON c.department_id = d.department_id
-- 4 offerings are picked on purpose so that students, offerings and the
-- SENG department repeat in the flat table (this is where the redundancy is)
WHERE e.offering_id IN (5, 10, 20, 21)
ORDER BY e.offering_id, e.student_id
LIMIT 20;

CREATE TABLE Norm_Student (
    student_id INT PRIMARY KEY,
    student_number VARCHAR(20) NOT NULL UNIQUE,
    student_name VARCHAR(120) NOT NULL
);

CREATE TABLE Norm_Department (
    department_id INT PRIMARY KEY,
    department_name VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE Norm_Course (
    course_code VARCHAR(20) PRIMARY KEY,
    course_name VARCHAR(150) NOT NULL,
    department_id INT NOT NULL,
    FOREIGN KEY (department_id) REFERENCES Norm_Department (department_id)
);

CREATE TABLE Norm_Offering (
    offering_id INT PRIMARY KEY,
    course_code VARCHAR(20) NOT NULL,
    FOREIGN KEY (course_code) REFERENCES Norm_Course (course_code)
);

CREATE TABLE Norm_Enrollment (
    student_id INT NOT NULL,
    offering_id INT NOT NULL,
    enrollment_date DATE NOT NULL,
    PRIMARY KEY (student_id, offering_id),
    FOREIGN KEY (student_id) REFERENCES Norm_Student (student_id),
    FOREIGN KEY (offering_id) REFERENCES Norm_Offering (offering_id)
);

INSERT INTO Norm_Student
SELECT DISTINCT
    student_id, student_number, student_name
FROM Normalization_Flat;

INSERT INTO Norm_Department
SELECT DISTINCT
    department_id, department_name
FROM Normalization_Flat;

INSERT INTO Norm_Course
SELECT DISTINCT
    course_code, course_name, department_id
FROM Normalization_Flat;

INSERT INTO Norm_Offering
SELECT DISTINCT
    offering_id, course_code
FROM Normalization_Flat;

INSERT INTO Norm_Enrollment
SELECT DISTINCT
    student_id, offering_id, enrollment_date
FROM Normalization_Flat;

CREATE OR REPLACE VIEW Normalization_Reconstructed AS
SELECT
    s.student_id,
    s.student_number,
    s.student_name,
    o.offering_id,
    c.course_code,
    c.course_name,
    d.department_id,
    d.department_name,
    e.enrollment_date
FROM Norm_Enrollment e
JOIN Norm_Student s
    ON e.student_id = s.student_id
JOIN Norm_Offering o
    ON e.offering_id = o.offering_id
JOIN Norm_Course c
    ON o.course_code = c.course_code
JOIN Norm_Department d
    ON c.department_id = d.department_id;

-- row counts of the decomposed tables
SELECT 'Norm_Student' AS tbl, COUNT(*) AS row_count FROM Norm_Student
UNION ALL SELECT 'Norm_Department', COUNT(*) FROM Norm_Department
UNION ALL SELECT 'Norm_Course', COUNT(*) FROM Norm_Course
UNION ALL SELECT 'Norm_Offering', COUNT(*) FROM Norm_Offering
UNION ALL SELECT 'Norm_Enrollment', COUNT(*) FROM Norm_Enrollment;

-- lossless check: same number of rows and no missing / extra rows
SELECT
    (SELECT COUNT(*) FROM Normalization_Flat)
        AS original_rows,
    (SELECT COUNT(*) FROM Normalization_Reconstructed)
        AS reconstructed_rows;

SELECT
    (
        SELECT COUNT(*)
        FROM Normalization_Flat f
        WHERE NOT EXISTS (
            SELECT 1
            FROM Normalization_Reconstructed r
            WHERE r.student_id = f.student_id
              AND r.student_number = f.student_number
              AND r.student_name = f.student_name
              AND r.offering_id = f.offering_id
              AND r.course_code = f.course_code
              AND r.course_name = f.course_name
              AND r.department_id = f.department_id
              AND r.department_name = f.department_name
              AND r.enrollment_date = f.enrollment_date
        )
    ) AS missing_rows,
    (
        SELECT COUNT(*)
        FROM Normalization_Reconstructed r
        WHERE NOT EXISTS (
            SELECT 1
            FROM Normalization_Flat f
            WHERE f.student_id = r.student_id
              AND f.student_number = r.student_number
              AND f.student_name = r.student_name
              AND f.offering_id = r.offering_id
              AND f.course_code = r.course_code
              AND f.course_name = r.course_name
              AND f.department_id = r.department_id
              AND f.department_name = r.department_name
              AND f.enrollment_date = r.enrollment_date
        )
    ) AS extra_rows;

-- FD checks: every query below should return an empty result
SELECT student_id
FROM Normalization_Flat
GROUP BY student_id
HAVING COUNT(DISTINCT student_number, student_name) > 1;

SELECT student_number
FROM Normalization_Flat
GROUP BY student_number
HAVING COUNT(DISTINCT student_id) > 1;

SELECT offering_id
FROM Normalization_Flat
GROUP BY offering_id
HAVING COUNT(DISTINCT course_code) > 1;

SELECT course_code
FROM Normalization_Flat
GROUP BY course_code
HAVING COUNT(DISTINCT course_name, department_id) > 1;

SELECT department_id
FROM Normalization_Flat
GROUP BY department_id
HAVING COUNT(DISTINCT department_name) > 1;

SELECT department_name
FROM Normalization_Flat
GROUP BY department_name
HAVING COUNT(DISTINCT department_id) > 1;

SELECT student_id, offering_id
FROM Normalization_Flat
GROUP BY student_id, offering_id
HAVING COUNT(DISTINCT enrollment_date) > 1;

SELECT student_id, offering_id, COUNT(*) AS duplicates
FROM Normalization_Flat
GROUP BY student_id, offering_id
HAVING COUNT(*) > 1;

SELECT student_number, offering_id, COUNT(*) AS duplicates
FROM Normalization_Flat
GROUP BY student_number, offering_id
HAVING COUNT(*) > 1;

SELECT * FROM Normalization_Flat;

SELECT * FROM Normalization_Reconstructed;
-- Same lossless check written shorter with EXCEPT (needs MySQL 8.0.31 or later).
-- Both results must be 0.
SELECT
    (SELECT COUNT(*) FROM (SELECT * FROM Normalization_Flat
                           EXCEPT SELECT * FROM Normalization_Reconstructed) AS m) AS missing_rows,
    (SELECT COUNT(*) FROM (SELECT * FROM Normalization_Reconstructed
                           EXCEPT SELECT * FROM Normalization_Flat) AS x) AS extra_rows;
