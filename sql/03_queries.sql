USE `course_performance_final`;

-- =========================================================
-- Q01 - MULTI-TABLE JOIN
-- Which students are enrolled in which courses?
-- =========================================================
SELECT
    s.student_number,
    u.first_name,
    u.last_name,
    c.course_code,
    c.course_name,
    e.enrollment_status
FROM Enrollment e
JOIN Student s ON e.student_id = s.user_id
JOIN `User` u ON s.user_id = u.user_id
JOIN CourseOffering co ON e.offering_id = co.offering_id
JOIN Course c ON co.course_id = c.course_id
ORDER BY s.student_number, c.course_code;


-- =========================================================
-- Q02 - MULTI-TABLE JOIN
-- Which instructors teach each course offering?
-- =========================================================
SELECT
    c.course_code,
    c.course_name,
    co.academic_year,
    co.semester,
    co.section_number,
    u.first_name AS instructor_first_name,
    u.last_name AS instructor_last_name,
    i.academic_title
FROM TeachingAssignment ta
JOIN Instructor i ON ta.instructor_id = i.user_id
JOIN `User` u ON i.user_id = u.user_id
JOIN CourseOffering co ON ta.offering_id = co.offering_id
JOIN Course c ON co.course_id = c.course_id
ORDER BY c.course_code, co.section_number;


-- =========================================================
-- Q03 - MULTI-TABLE JOIN
-- What assessment scores have students received?
-- =========================================================
SELECT
    s.student_number,
    u.first_name,
    u.last_name,
    c.course_code,
    a.assessment_name,
    sc.score,
    a.max_score,
    sc.graded_at
FROM AssessmentScore sc
JOIN Enrollment e ON sc.enrollment_id = e.enrollment_id
JOIN Student s ON e.student_id = s.user_id
JOIN `User` u ON s.user_id = u.user_id
JOIN Assessment a ON sc.assessment_id = a.assessment_id
JOIN CourseOffering co ON e.offering_id = co.offering_id
JOIN Course c ON co.course_id = c.course_id
WHERE a.offering_id = e.offering_id
ORDER BY s.student_number, c.course_code, a.assessment_name;


-- =========================================================
-- Q04 - OUTER JOIN
-- Which courses have no course offerings?
-- =========================================================
SELECT
    c.course_id,
    c.course_code,
    c.course_name
FROM Course c
LEFT JOIN CourseOffering co ON c.course_id = co.course_id
WHERE co.offering_id IS NULL;


-- =========================================================
-- Q05 - OUTER JOIN
-- How many students are enrolled in each course offering, including offerings with zero enrollments?
-- =========================================================
SELECT
    co.offering_id,
    c.course_code,
    co.semester,
    co.section_number,
    COUNT(e.enrollment_id) AS total_enrollments
FROM CourseOffering co
JOIN Course c ON co.course_id = c.course_id
LEFT JOIN Enrollment e ON co.offering_id = e.offering_id
GROUP BY
    co.offering_id,
    c.course_code,
    co.semester,
    co.section_number
ORDER BY co.offering_id;


-- =========================================================
-- Q06 - GROUP BY + HAVING
-- Which course offerings have more than ten enrollments?
-- =========================================================
SELECT
    co.offering_id,
    c.course_code,
    COUNT(e.enrollment_id) AS student_count
FROM CourseOffering co
JOIN Course c ON co.course_id = c.course_id
JOIN Enrollment e ON co.offering_id = e.offering_id
GROUP BY co.offering_id, c.course_code
HAVING COUNT(e.enrollment_id) > 10
ORDER BY student_count DESC;


-- =========================================================
-- Q07 - GROUP BY + HAVING
-- Which assessments have an average score of at least 70?
-- =========================================================
SELECT
    a.assessment_id,
    a.assessment_name,
    COUNT(sc.enrollment_id) AS graded_students,
    ROUND(AVG(sc.score / a.max_score * 100), 2)
        AS average_percentage
FROM Assessment a
JOIN AssessmentScore sc
    ON a.assessment_id = sc.assessment_id
GROUP BY a.assessment_id, a.assessment_name
HAVING AVG(sc.score / a.max_score * 100) >= 70
ORDER BY average_percentage DESC;


-- =========================================================
-- Q08 - NESTED SUBQUERY
-- Which students have an average assessment percentage above the overall average?
-- =========================================================
SELECT
    s.student_number,
    u.first_name,
    u.last_name
FROM Student s
JOIN `User` u ON s.user_id = u.user_id
WHERE s.user_id IN (
    SELECT e.student_id
    FROM Enrollment e
    JOIN AssessmentScore sc ON sc.enrollment_id = e.enrollment_id
    JOIN Assessment a ON a.assessment_id = sc.assessment_id
    GROUP BY e.student_id
    HAVING AVG(sc.score / a.max_score * 100) > (
        SELECT AVG(sc2.score / a2.max_score * 100)
        FROM AssessmentScore sc2
        JOIN Assessment a2 ON a2.assessment_id = sc2.assessment_id
    )
)
ORDER BY s.student_number;


-- =========================================================
-- Q09 - CORRELATED SUBQUERY
-- Which assessment scores are above the average percentage for their respective assessments?
-- =========================================================
SELECT
    sc.enrollment_id,
    sc.assessment_id,
    a.assessment_name,
    sc.score,
    ROUND(sc.score / a.max_score * 100, 2)
        AS score_percentage
FROM AssessmentScore sc
JOIN Assessment a ON sc.assessment_id = a.assessment_id
WHERE (sc.score / a.max_score * 100) > (
    SELECT AVG(sc2.score / a.max_score * 100)
    FROM AssessmentScore sc2
    WHERE sc2.assessment_id = sc.assessment_id
)
ORDER BY sc.assessment_id, score_percentage DESC;


-- =========================================================
-- Q10 - NOT EXISTS
-- Which students have never enrolled in any course?
-- =========================================================
SELECT
    s.student_number,
    u.first_name,
    u.last_name
FROM Student s
JOIN `User` u ON s.user_id = u.user_id
WHERE NOT EXISTS (
    SELECT 1
    FROM Enrollment e
    WHERE e.student_id = s.user_id
)
ORDER BY s.student_number;


-- =========================================================
-- Q11 - SET OPERATION (UNION)
-- Which users are students or instructors?
-- =========================================================
SELECT
    u.user_id,
    u.first_name,
    u.last_name,
    'Student' AS user_type
FROM `User` u
JOIN Student s ON u.user_id = s.user_id

UNION

SELECT
    u.user_id,
    u.first_name,
    u.last_name,
    'Instructor' AS user_type
FROM `User` u
JOIN Instructor i ON u.user_id = i.user_id
ORDER BY user_id, user_type;


-- =========================================================
-- Q12 - COMMON TABLE EXPRESSION (CTE)
-- What is the average normalized assessment percentage for each course offering?
-- =========================================================
WITH OfferingScores AS (
    SELECT
        e.offering_id,
        sc.score / a.max_score * 100 AS score_percentage
    FROM Enrollment e
    JOIN AssessmentScore sc
        ON e.enrollment_id = sc.enrollment_id
    JOIN Assessment a
        ON sc.assessment_id = a.assessment_id
       AND a.offering_id = e.offering_id
)
SELECT
    co.offering_id,
    c.course_code,
    ROUND(AVG(os.score_percentage), 2)
        AS average_assessment_percentage
FROM CourseOffering co
JOIN Course c ON co.course_id = c.course_id
LEFT JOIN OfferingScores os
    ON co.offering_id = os.offering_id
GROUP BY co.offering_id, c.course_code
ORDER BY co.offering_id;


-- =========================================================
-- Q13 - AGGREGATION
-- How many courses belong to each department?
-- =========================================================
SELECT
    d.department_code,
    d.department_name,
    COUNT(c.course_id) AS total_courses
FROM Department d
LEFT JOIN Course c ON d.department_id = c.department_id
GROUP BY d.department_id, d.department_code, d.department_name
ORDER BY total_courses DESC, d.department_code;


-- =========================================================
-- Q14 - WEIGHTED GRADE CALCULATION
-- What is each student's weighted total for an offering?
-- =========================================================
SELECT
    s.student_number,
    c.course_code,
    e.offering_id,
    ROUND(
        SUM(
            (sc.score / a.max_score) * a.weight
        ), 2
    ) AS weighted_total,
    ROUND(SUM(a.weight), 2) AS graded_weight
FROM Enrollment e
JOIN Student s ON e.student_id = s.user_id
JOIN CourseOffering co ON e.offering_id = co.offering_id
JOIN Course c ON co.course_id = c.course_id
JOIN Assessment a ON a.offering_id = co.offering_id
JOIN AssessmentScore sc
    ON sc.enrollment_id = e.enrollment_id
   AND sc.assessment_id = a.assessment_id
GROUP BY
    e.enrollment_id,
    s.student_number,
    c.course_code,
    e.offering_id
ORDER BY s.student_number, c.course_code;


-- =========================================================
-- Q15 - GRADE CUTOFF LOOKUP
-- What letter grades correspond to students' weighted totals according to their course offering's grade scale?
-- =========================================================
WITH StudentTotals AS (
    SELECT
        e.enrollment_id,
        e.student_id,
        e.offering_id,
        ROUND(
            SUM((sc.score / a.max_score) * a.weight), 2
        ) AS weighted_total,
        SUM(a.weight) AS graded_weight
    FROM Enrollment e
    JOIN Assessment a ON a.offering_id = e.offering_id
    JOIN AssessmentScore sc
        ON sc.enrollment_id = e.enrollment_id
       AND sc.assessment_id = a.assessment_id
    GROUP BY
        e.enrollment_id,
        e.student_id,
        e.offering_id
)
SELECT
    s.student_number,
    c.course_code,
    st.weighted_total,
    gc.letter_grade
FROM StudentTotals st
JOIN Student s ON st.student_id = s.user_id
JOIN CourseOffering co ON st.offering_id = co.offering_id
JOIN Course c ON co.course_id = c.course_id
LEFT JOIN GradeCutoff gc
    ON gc.grade_scale_id = co.grade_scale_id
   AND st.weighted_total BETWEEN gc.min_score AND gc.max_score
WHERE st.graded_weight = (
    SELECT SUM(a2.weight)
    FROM Assessment a2
    WHERE a2.offering_id = st.offering_id
)
AND st.graded_weight = 100
ORDER BY s.student_number, c.course_code;

-- End of Phase 3 SQL Queries
