
# SE 2230 – Database Systems
## Phase 1: Course Performance Management System

### 1. Project Description

The Course Performance Management System is a database-driven application designed to manage students' academic performance across university courses. The system allows instructors to define course assessments, assign grading weights, record student scores, and calculate weighted final grades.

Students can view their assessment results and overall course performance. The system supports multiple grading scales, letter-grade cutoffs, and academic performance reports.

The application will use MySQL 8 for database management and Python Flask for its web interface.

### 2. Six Core Use Cases

**UC1 – Manage Students and Instructors**

An administrator can register and manage student and instructor information.

**UC2 – Manage Courses and Course Offerings**

An administrator can create courses, define semester-specific course offerings, and assign instructors.

**UC3 – Enroll Students in Courses**

An administrator can enroll students in course offerings and manage enrollment status.

**UC4 – Configure Assessments and Grading Scales**

An instructor can create assessments, specify maximum scores and grading weights, and select a grading scale.

**UC5 – Record and Update Assessment Scores**

An instructor can enter or update assessment scores for students enrolled in a course.

**UC6 – View Academic Performance**

Students can view their assessment scores, weighted course totals, and corresponding letter grades.

### 3. Functional Requirements

**FR1.** The system shall store user information, including names, unique email addresses, and securely hashed passwords.

**FR2.** The system shall support Student and Instructor as specialized user types, each with role-specific attributes.

**FR3.** The system shall manage academic departments, courses, and semester-specific course offerings.

**FR4.** The system shall allow multiple instructors to be assigned to course offerings and record each assignment date.

**FR5.** The system shall allow students to enroll in course offerings and prevent duplicate enrollments in the same offering.

**FR6.** The system shall allow instructors to create assessments with maximum scores and percentage weights.

**FR7.** The system shall record and update assessment scores only for students enrolled in the corresponding course offering.

**FR8.** The system shall reject assessment scores below zero or above the assessment's maximum score and prevent duplicate scores for the same enrollment-assessment pair.

**FR9.** The system shall calculate weighted course totals and determine letter grades using the grading scale assigned to each course offering.

**FR10.** The system shall maintain an audit log of relevant database changes.

### 4. Assumptions and Business Rules

**A1.** Each user has a unique email address. A user may be a Student, an Instructor, both, or neither.

**A2.** Each course belongs to exactly one academic department. A department may offer zero or more courses.

**A3.** Each course offering belongs to exactly one course and is identified by its offering_id. A course may have multiple offerings across academic years, semesters, and sections.

**A4.** Each course offering uses exactly one grading scale and may have multiple instructors and enrolled students.

**A5.** A student may enroll in multiple course offerings but cannot enroll more than once in the same offering.

**A6.** Each assessment belongs to exactly one course offering. Assessment weights are percentages, and the weights of a completed grading scheme must total 100%.

**A7.** Each assessment score belongs to exactly one enrollment and one assessment from the same course offering. Each enrollment-assessment pair can have at most one score.

**A8.** Each grading scale defines letter-grade cutoffs with non-overlapping score intervals. Each GradeCutoff belongs to exactly one GradeScale.

**A9.** A completed assessment score must be between zero and the assessment's maximum score. Missing scores are not automatically treated as zero unless the grading policy specifies this.

**A10.** AuditLog records relevant database changes. It does not require a direct foreign key to every audited business table.

### 5. Conceptual ER Design Decisions

**Weak Entity:** GradeCutoff is modeled as a weak entity identified by GradeScale. Its partial key is letter_grade, and its full identifier is (grade_scale_id, letter_grade). GradeCutoff has total participation in the identifying relationship.

**Specialization:** User is specialized into Student and Instructor. The specialization is partial and overlapping, allowing a user to belong to either subtype, both subtypes, or neither.

**Many-to-Many Relationships:**
- Student and CourseOffering have an M:N relationship represented by Enrollment, which stores enrollment_date and enrollment_status.
- Instructor and CourseOffering have an M:N relationship represented by TeachingAssignment, which stores assigned_at as a relationship attribute.

**Participation Constraints:**
- Every Enrollment must reference exactly one Student and one CourseOffering.
- Every TeachingAssignment must reference exactly one Instructor and one CourseOffering.
- Every Course belongs to exactly one Department.
- Every CourseOffering belongs to exactly one Course and uses exactly one GradeScale.
- Every Assessment belongs to exactly one CourseOffering.
- Every AssessmentScore references exactly one Enrollment and one Assessment.
- Every GradeCutoff belongs to exactly one GradeScale.
- Parent entities may initially have no related child records unless an additional business rule requires otherwise.

**ER Diagram:** The accompanying er_diagram.png contains the relational EER representation of the database. Enrollment and TeachingAssignment implement the two M:N relationships, while GradeCutoff and the User subtypes represent the weak entity and specialization concepts. The conceptual notation and participation constraints must be verified with the instructor.
