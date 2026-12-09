USE course_performance_final;

CREATE ROLE IF NOT EXISTS 'cpms_final_viewer';
CREATE ROLE IF NOT EXISTS 'cpms_final_grade_editor';

GRANT SELECT ON course_performance_final.vw_public_student_info TO 'cpms_final_viewer';
GRANT SELECT ON course_performance_final.vw_course_statistics TO 'cpms_final_viewer';

GRANT SELECT ON course_performance_final.vw_student_assessment_results TO 'cpms_final_grade_editor';
GRANT SELECT ON course_performance_final.AssessmentScore TO 'cpms_final_grade_editor';
GRANT UPDATE (score, graded_at) ON course_performance_final.AssessmentScore TO 'cpms_final_grade_editor';

SHOW GRANTS FOR 'cpms_final_viewer';
SHOW GRANTS FOR 'cpms_final_grade_editor';

-- ---------------------------------------------------------
-- Test accounts, one for each role (only for testing roles,
-- the Flask app uses its own account from 06_app_permissions.sql)
-- ---------------------------------------------------------
CREATE USER IF NOT EXISTS 'cpms_viewer_test'@'localhost' IDENTIFIED BY 'ViewerTest_2026!';
CREATE USER IF NOT EXISTS 'cpms_editor_test'@'localhost' IDENTIFIED BY 'EditorTest_2026!';

GRANT 'cpms_final_viewer' TO 'cpms_viewer_test'@'localhost';
GRANT 'cpms_final_grade_editor' TO 'cpms_editor_test'@'localhost';

-- without a default role the user has to run SET ROLE after every login
SET DEFAULT ROLE ALL TO 'cpms_viewer_test'@'localhost';
SET DEFAULT ROLE ALL TO 'cpms_editor_test'@'localhost';

SHOW GRANTS FOR 'cpms_viewer_test'@'localhost' USING 'cpms_final_viewer';
SHOW GRANTS FOR 'cpms_editor_test'@'localhost' USING 'cpms_final_grade_editor';

-- How we tested (log in as each user in a new Workbench connection
-- or with: mysql -u cpms_viewer_test -p course_performance_final)
--
-- cpms_viewer_test:
--   SELECT * FROM vw_public_student_info;          -- works
--   SELECT * FROM vw_course_statistics;            -- works
--   SELECT * FROM `User`;                          -- ERROR 1142 (denied)
--   SELECT * FROM AssessmentScore;                 -- ERROR 1142 (denied)
--
-- cpms_editor_test:
--   SELECT * FROM vw_student_assessment_results;   -- works
--   START TRANSACTION;
--   UPDATE AssessmentScore SET score = 15.00
--    WHERE enrollment_id = 1 AND assessment_id = 33; -- works (1 row)
--   ROLLBACK;
--   DELETE FROM AssessmentScore WHERE enrollment_id = 1;  -- ERROR 1142 (denied)
--   SELECT * FROM `User`;                          -- ERROR 1142 (denied)
