USE `course_performance_final`;

SELECT 'Student' AS table_name, COUNT(*) AS actual FROM `Student`
UNION ALL
SELECT 'Department' AS table_name, COUNT(*) AS actual FROM `Department`
UNION ALL
SELECT 'Instructor' AS table_name, COUNT(*) AS actual FROM `Instructor`
UNION ALL
SELECT 'Course' AS table_name, COUNT(*) AS actual FROM `Course`
UNION ALL
SELECT 'CourseOffering' AS table_name, COUNT(*) AS actual FROM `CourseOffering`
UNION ALL
SELECT 'Enrollment' AS table_name, COUNT(*) AS actual FROM `Enrollment`
UNION ALL
SELECT 'Assessment' AS table_name, COUNT(*) AS actual FROM `Assessment`
UNION ALL
SELECT 'AssessmentScore' AS table_name, COUNT(*) AS actual FROM `AssessmentScore`
UNION ALL
SELECT 'TeachingAssignment' AS table_name, COUNT(*) AS actual FROM `TeachingAssignment`
UNION ALL
SELECT 'GradeScale' AS table_name, COUNT(*) AS actual FROM `GradeScale`
UNION ALL
SELECT 'GradeCutoff' AS table_name, COUNT(*) AS actual FROM `GradeCutoff`
UNION ALL
SELECT 'AuditLog' AS table_name, COUNT(*) AS actual FROM `AuditLog`
UNION ALL
SELECT 'Admin' AS table_name, COUNT(*) AS actual FROM `Admin`;
SHOW FULL TABLES;
SHOW TRIGGERS;
