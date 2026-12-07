CREATE DATABASE `course_performance_final` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `course_performance_final`;

CREATE TABLE `User` (
  `user_id` int NOT NULL AUTO_INCREMENT,
  `first_name` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `last_name` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `email` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `password_hash` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`user_id`),
  UNIQUE KEY `uq_user_email` (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `Student` (
  `user_id` int NOT NULL,
  `student_number` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `admission_year` smallint NOT NULL,
  PRIMARY KEY (`user_id`),
  UNIQUE KEY `uq_student_number` (`student_number`),
  CONSTRAINT `fk_student_user` FOREIGN KEY (`user_id`) REFERENCES `User` (`user_id`),
  CONSTRAINT `chk_student_admission_year` CHECK ((`admission_year` between 1900 and 2100))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `Instructor` (
  `user_id` int NOT NULL,
  `employee_number` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `academic_title` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`user_id`),
  UNIQUE KEY `uq_instructor_employee_number` (`employee_number`),
  CONSTRAINT `fk_instructor_user` FOREIGN KEY (`user_id`) REFERENCES `User` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `Admin` (
  `user_id` int NOT NULL,
  PRIMARY KEY (`user_id`),
  CONSTRAINT `admin_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `User` (`user_id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `Department` (
  `department_id` int NOT NULL AUTO_INCREMENT,
  `department_name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `department_code` varchar(15) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`department_id`),
  UNIQUE KEY `uq_department_name` (`department_name`),
  UNIQUE KEY `uq_department_code` (`department_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `Course` (
  `course_id` int NOT NULL AUTO_INCREMENT,
  `course_code` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `course_name` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `credits` tinyint NOT NULL,
  `department_id` int NOT NULL,
  PRIMARY KEY (`course_id`),
  UNIQUE KEY `uq_course_code` (`course_code`),
  KEY `fk_course_department` (`department_id`),
  CONSTRAINT `fk_course_department` FOREIGN KEY (`department_id`) REFERENCES `Department` (`department_id`),
  CONSTRAINT `chk_course_credits` CHECK ((`credits` between 1 and 30))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `GradeScale` (
  `grade_scale_id` int NOT NULL AUTO_INCREMENT,
  `scale_name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`grade_scale_id`),
  UNIQUE KEY `uq_grade_scale_name` (`scale_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `CourseOffering` (
  `offering_id` int NOT NULL AUTO_INCREMENT,
  `course_id` int NOT NULL,
  `academic_year` varchar(9) COLLATE utf8mb4_unicode_ci NOT NULL,
  `semester` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `section_number` int NOT NULL,
  `grade_scale_id` int NOT NULL,
  PRIMARY KEY (`offering_id`),
  UNIQUE KEY `uq_course_offering` (`course_id`,`academic_year`,`semester`,`section_number`),
  KEY `fk_offering_grade_scale` (`grade_scale_id`),
  CONSTRAINT `fk_offering_course` FOREIGN KEY (`course_id`) REFERENCES `Course` (`course_id`),
  CONSTRAINT `fk_offering_grade_scale` FOREIGN KEY (`grade_scale_id`) REFERENCES `GradeScale` (`grade_scale_id`),
  CONSTRAINT `chk_section_number` CHECK ((`section_number` > 0)),
  CONSTRAINT `chk_semester` CHECK ((`semester` in (_utf8mb4'Fall',_utf8mb4'Spring',_utf8mb4'Summer')))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `GradeCutoff` (
  `grade_scale_id` int NOT NULL,
  `letter_grade` varchar(2) COLLATE utf8mb4_unicode_ci NOT NULL,
  `min_score` decimal(5,2) NOT NULL,
  `max_score` decimal(5,2) NOT NULL,
  PRIMARY KEY (`grade_scale_id`,`letter_grade`),
  CONSTRAINT `fk_cutoff_grade_scale` FOREIGN KEY (`grade_scale_id`) REFERENCES `GradeScale` (`grade_scale_id`),
  CONSTRAINT `chk_grade_cutoff` CHECK (((`min_score` >= 0) and (`max_score` <= 100) and (`min_score` <= `max_score`)))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `Assessment` (
  `assessment_id` int NOT NULL AUTO_INCREMENT,
  `offering_id` int NOT NULL,
  `assessment_name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `max_score` decimal(5,2) NOT NULL,
  `weight` decimal(5,2) NOT NULL,
  PRIMARY KEY (`assessment_id`),
  KEY `fk_assessment_offering` (`offering_id`),
  CONSTRAINT `fk_assessment_offering` FOREIGN KEY (`offering_id`) REFERENCES `CourseOffering` (`offering_id`),
  CONSTRAINT `chk_assessment_max_score` CHECK (((`max_score` > 0) and (`max_score` <= 100))),
  CONSTRAINT `chk_assessment_weight` CHECK (((`weight` > 0) and (`weight` <= 100)))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `Enrollment` (
  `enrollment_id` int NOT NULL AUTO_INCREMENT,
  `student_id` int NOT NULL,
  `offering_id` int NOT NULL,
  `enrollment_date` date NOT NULL,
  `enrollment_status` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`enrollment_id`),
  UNIQUE KEY `uq_enrollment_student_offering` (`student_id`,`offering_id`),
  KEY `fk_enrollment_offering` (`offering_id`),
  CONSTRAINT `fk_enrollment_offering` FOREIGN KEY (`offering_id`) REFERENCES `CourseOffering` (`offering_id`),
  CONSTRAINT `fk_enrollment_student` FOREIGN KEY (`student_id`) REFERENCES `Student` (`user_id`),
  CONSTRAINT `chk_enrollment_status` CHECK ((`enrollment_status` in (_utf8mb4'Active',_utf8mb4'Completed',_utf8mb4'Dropped')))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `AssessmentScore` (
  `enrollment_id` int NOT NULL,
  `assessment_id` int NOT NULL,
  `score` decimal(5,2) NOT NULL,
  `graded_at` datetime DEFAULT NULL,
  PRIMARY KEY (`enrollment_id`,`assessment_id`),
  KEY `fk_score_assessment` (`assessment_id`),
  CONSTRAINT `fk_score_assessment` FOREIGN KEY (`assessment_id`) REFERENCES `Assessment` (`assessment_id`),
  CONSTRAINT `fk_score_enrollment` FOREIGN KEY (`enrollment_id`) REFERENCES `Enrollment` (`enrollment_id`),
  CONSTRAINT `chk_assessment_score` CHECK (((`score` >= 0) and (`score` <= 100)))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `TeachingAssignment` (
  `instructor_id` int NOT NULL,
  `offering_id` int NOT NULL,
  `assigned_at` datetime NOT NULL,
  PRIMARY KEY (`instructor_id`,`offering_id`),
  KEY `fk_assignment_offering` (`offering_id`),
  CONSTRAINT `fk_assignment_instructor` FOREIGN KEY (`instructor_id`) REFERENCES `Instructor` (`user_id`),
  CONSTRAINT `fk_assignment_offering` FOREIGN KEY (`offering_id`) REFERENCES `CourseOffering` (`offering_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `AuditLog` (
  `audit_id` int NOT NULL AUTO_INCREMENT,
  `table_name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `record_id` int NOT NULL,
  `assessment_id` int DEFAULT NULL,
  `action_type` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `old_value` text COLLATE utf8mb4_unicode_ci,
  `new_value` text COLLATE utf8mb4_unicode_ci,
  `changed_at` datetime NOT NULL,
  `changed_by` int DEFAULT NULL,
  PRIMARY KEY (`audit_id`),
  CONSTRAINT `chk_audit_action` CHECK ((`action_type` in (_utf8mb4'INSERT',_utf8mb4'UPDATE',_utf8mb4'DELETE')))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
