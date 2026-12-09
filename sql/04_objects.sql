USE course_performance_final;

-- VIEW 1: Student Assessment Results
CREATE OR REPLACE VIEW vw_student_assessment_results AS
SELECT
    s.student_number,
    u.first_name,
    u.last_name,
    c.course_code,
    a.assessment_name,
    sc.score,
    a.max_score,
    a.weight
FROM AssessmentScore sc
JOIN Enrollment e ON sc.enrollment_id = e.enrollment_id
JOIN Student s ON e.student_id = s.user_id
JOIN `User` u ON s.user_id = u.user_id
JOIN Assessment a ON sc.assessment_id = a.assessment_id
JOIN CourseOffering co ON e.offering_id = co.offering_id
JOIN Course c ON co.course_id = c.course_id
WHERE a.offering_id = e.offering_id;

-- VIEW 2: Course Enrollment Statistics
CREATE OR REPLACE VIEW vw_course_statistics AS
SELECT
    co.offering_id,
    c.course_code,
    c.course_name,
    COUNT(e.enrollment_id) AS total_students
FROM CourseOffering co
JOIN Course c ON co.course_id = c.course_id
LEFT JOIN Enrollment e ON co.offering_id = e.offering_id
GROUP BY co.offering_id, c.course_code, c.course_name;

-- VIEW 3: Public Student Information
-- Sensitive columns such as email and password_hash are excluded.
CREATE OR REPLACE VIEW vw_public_student_info AS
SELECT
    s.student_number,
    u.first_name,
    u.last_name,
    s.admission_year
FROM Student s
JOIN `User` u ON s.user_id = u.user_id;
-- =========================================================
-- FUNCTION: Calculate weighted assessment contribution
-- =========================================================

DROP FUNCTION IF EXISTS fn_weighted_contribution;

DELIMITER $$

CREATE FUNCTION fn_weighted_contribution(
    p_score DECIMAL(5,2),
    p_max_score DECIMAL(5,2),
    p_weight DECIMAL(5,2)
)
RETURNS DECIMAL(7,2)
DETERMINISTIC
NO SQL
BEGIN
    IF p_max_score <= 0 THEN
        RETURN NULL;
    END IF;

    RETURN ROUND((p_score / p_max_score) * p_weight, 2);
END$$

DELIMITER ;


-- =========================================================
-- PROCEDURE: Calculate a student's weighted total
-- =========================================================

DROP PROCEDURE IF EXISTS sp_student_weighted_total;

DELIMITER $$

CREATE PROCEDURE sp_student_weighted_total(
    IN p_enrollment_id INT
)
READS SQL DATA
BEGIN
    SELECT
        e.enrollment_id,
        s.student_number,
        c.course_code,
        ROUND(
            SUM(
                fn_weighted_contribution(
                    sc.score,
                    a.max_score,
                    a.weight
                )
            ), 2
        ) AS weighted_total
    FROM Enrollment e
    JOIN Student s
        ON e.student_id = s.user_id
    JOIN CourseOffering co
        ON e.offering_id = co.offering_id
    JOIN Course c
        ON co.course_id = c.course_id
    JOIN Assessment a
        ON a.offering_id = co.offering_id
    JOIN AssessmentScore sc
        ON sc.enrollment_id = e.enrollment_id
       AND sc.assessment_id = a.assessment_id
    WHERE e.enrollment_id = p_enrollment_id
    GROUP BY
        e.enrollment_id,
        s.student_number,
        c.course_code;
END$$

DELIMITER ;
-- =========================================================
-- TRIGGER 1: Audit log for assessment scores
-- One trigger per event (INSERT / UPDATE / DELETE).
-- record_id = enrollment_id, assessment_id says which assessment.
-- changed_by comes from the session variable @app_user_id that the
-- Flask app sets before it changes a score. If the change is made
-- directly in Workbench the variable is NULL, so changed_by is NULL.
-- =========================================================

DROP TRIGGER IF EXISTS trg_assessment_score_audit;
DROP TRIGGER IF EXISTS trg_assessment_score_audit_insert;
DROP TRIGGER IF EXISTS trg_assessment_score_audit_delete;

DELIMITER $$

CREATE TRIGGER trg_assessment_score_audit
AFTER UPDATE ON AssessmentScore
FOR EACH ROW
BEGIN
    IF NOT (OLD.score <=> NEW.score) THEN
        INSERT INTO AuditLog (
            table_name, record_id, assessment_id, action_type,
            old_value, new_value, changed_at, changed_by
        )
        VALUES (
            'AssessmentScore', NEW.enrollment_id, NEW.assessment_id, 'UPDATE',
            CAST(OLD.score AS CHAR), CAST(NEW.score AS CHAR), NOW(), @app_user_id
        );
    END IF;
END$$

CREATE TRIGGER trg_assessment_score_audit_insert
AFTER INSERT ON AssessmentScore
FOR EACH ROW
BEGIN
    INSERT INTO AuditLog (
        table_name, record_id, assessment_id, action_type,
        old_value, new_value, changed_at, changed_by
    )
    VALUES (
        'AssessmentScore', NEW.enrollment_id, NEW.assessment_id, 'INSERT',
        NULL, CAST(NEW.score AS CHAR), NOW(), @app_user_id
    );
END$$

CREATE TRIGGER trg_assessment_score_audit_delete
AFTER DELETE ON AssessmentScore
FOR EACH ROW
BEGIN
    INSERT INTO AuditLog (
        table_name, record_id, assessment_id, action_type,
        old_value, new_value, changed_at, changed_by
    )
    VALUES (
        'AssessmentScore', OLD.enrollment_id, OLD.assessment_id, 'DELETE',
        CAST(OLD.score AS CHAR), NULL, NOW(), @app_user_id
    );
END$$

DELIMITER ;


-- =========================================================
-- TRIGGER 2: Validate inserted assessment scores
-- =========================================================

DROP TRIGGER IF EXISTS trg_validate_assessment_score;

DELIMITER $$

CREATE TRIGGER trg_validate_assessment_score
BEFORE INSERT ON AssessmentScore
FOR EACH ROW
BEGIN
    DECLARE v_max_score DECIMAL(5,2);
    DECLARE v_offering_id INT;
    DECLARE v_enrollment_offering_id INT;

    SELECT max_score, offering_id
    INTO v_max_score, v_offering_id
    FROM Assessment
    WHERE assessment_id = NEW.assessment_id;

    SELECT offering_id
    INTO v_enrollment_offering_id
    FROM Enrollment
    WHERE enrollment_id = NEW.enrollment_id;

    IF NEW.score > v_max_score THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Score exceeds assessment maximum';
    END IF;

    IF v_offering_id <> v_enrollment_offering_id THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Assessment and enrollment belong to different offerings';
    END IF;
END$$

DELIMITER ;

-- =========================================================
-- TRIGGER 3: Validate updated assessment scores
-- =========================================================

DROP TRIGGER IF EXISTS trg_validate_assessment_score_update;

DELIMITER $$

CREATE TRIGGER trg_validate_assessment_score_update
BEFORE UPDATE ON AssessmentScore
FOR EACH ROW
BEGIN
    DECLARE v_max_score DECIMAL(5,2);
    DECLARE v_assessment_offering_id INT;
    DECLARE v_enrollment_offering_id INT;

    SELECT max_score, offering_id
    INTO v_max_score, v_assessment_offering_id
    FROM Assessment
    WHERE assessment_id = NEW.assessment_id;

    SELECT offering_id
    INTO v_enrollment_offering_id
    FROM Enrollment
    WHERE enrollment_id = NEW.enrollment_id;

    IF NEW.score > v_max_score THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Score exceeds assessment maximum';
    END IF;

    IF v_assessment_offering_id <> v_enrollment_offering_id THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Assessment and enrollment belong to different offerings';
    END IF;
END$$

DELIMITER ;
