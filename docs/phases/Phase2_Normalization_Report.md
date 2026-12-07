
# SE2230 – Database Systems
## Phase 2: Normalization Report

**Project:** Course Performance Management System  
**Section:** 2  
**Database:** MySQL 8.0

---

## 1. Introduction

This report presents the normalization process performed
for the Course Performance Management System database.

The purpose of normalization is to reduce data redundancy,
prevent insertion, update, and deletion anomalies, and
improve data consistency.

A flat relation containing 9 attributes and 20 records
was constructed using sample data from the database.

The normalization process includes:

- Identification of functional dependencies
- Determination of candidate keys
- Attribute closure calculations
- Identification of BCNF violations
- Decomposition into BCNF relations
- Lossless join verification

The original flat relation was decomposed into five
relations. SQL verification confirmed that all 20
original records could be reconstructed without
missing or additional records.

---

## 2. Initial Unnormalized Relation

The initial relation is named `Normalization_Flat`.

Its attributes are:

1. student_id
2. student_number
3. student_name
4. offering_id
5. course_code
6. course_name
7. department_id
8. department_name
9. enrollment_date

The relation contains 20 records.

Its candidate key is:

**(student_id, offering_id)**

The relation contains redundant student, course,
and department information, which motivates
normalization into BCNF.

---

## 3. Functional Dependencies and Candidate Keys

### 3.1 Functional Dependencies

The following functional dependencies (FDs) are
identified based on the database's business rules:

FD1: student_id → student_number, student_name

FD2: offering_id → course_code

FD3: course_code → course_name, department_id

FD4: department_id → department_name

FD5: (student_id, offering_id) → enrollment_date

These dependencies describe the relationships
between students, course offerings, courses,
departments, and enrollments.

### 3.2 Candidate Key Identification

Let R be the initial relation:

R(student_id, student_number, student_name,
  offering_id, course_code, course_name,
  department_id, department_name, enrollment_date)

The candidate key is:

K = {student_id, offering_id}

### 3.3 Attribute Closure Calculation

Step 1: Start with the candidate key.

K+ = {student_id, offering_id}

Step 2: Apply FD1.

K+ = {student_id, offering_id,
      student_number, student_name}

Step 3: Apply FD2.

K+ = {student_id, offering_id,
      student_number, student_name,
      course_code}

Step 4: Apply FD3.

K+ = {student_id, offering_id,
      student_number, student_name,
      course_code, course_name,
      department_id}

Step 5: Apply FD4.

K+ = {student_id, offering_id,
      student_number, student_name,
      course_code, course_name,
      department_id, department_name}

Step 6: Apply FD5.

K+ = {student_id, offering_id,
      student_number, student_name,
      course_code, course_name,
      department_id, department_name,
      enrollment_date}

Therefore, K+ contains all nine attributes of R.

### 3.4 Minimality Verification

The closure of student_id alone does not contain
offering_id or enrollment_date.

The closure of offering_id alone does not contain
student_id or student_number.

Therefore, neither attribute alone is a superkey.

Since their combination determines all attributes,
{student_id, offering_id} is a minimal superkey
and therefore a candidate key.

No other candidate key exists under the stated FDs,
because neither student_id nor offering_id can be
derived from the remaining attributes.

### 3.5 SQL Verification

SQL GROUP BY and HAVING queries were used to
check the sample data for functional dependency
violations and duplicate candidate keys.

All executed checks returned zero violating rows.

These results confirm consistency with the stated
functional dependencies in the sample dataset.
The dependencies themselves are based on the
database's business rules.

---

## 4. BCNF Violations and Decomposition

### 4.1 Boyce-Codd Normal Form (BCNF)

A relation is in Boyce-Codd Normal Form (BCNF)
if, for every non-trivial functional dependency
X → Y, X is a superkey of the relation.

The candidate key of Normalization_Flat is:

(student_id, offering_id)

However, several non-trivial functional
dependencies have determinants that are
not superkeys.

### 4.2 BCNF Violations

| Functional Dependency | BCNF Status | Explanation |
|---|---|---|
| student_id → student_number, student_name | Violation | student_id is not a superkey |
| offering_id → course_code | Violation | offering_id is not a superkey |
| course_code → course_name, department_id | Violation | course_code is not a superkey |
| department_id → department_name | Violation | department_id is not a superkey |
| (student_id, offering_id) → enrollment_date | Satisfied | The determinant is a candidate key |

These violations cause repeated student,
course, and department information.

For example, changing a department name
may require updating multiple records in
the original flat relation.

### 4.3 BCNF Decomposition

The original relation was decomposed into
the following five relations:

**R1: Norm_Student**

(student_id, student_number, student_name)

Primary Key: student_id

**R2: Norm_Department**

(department_id, department_name)

Primary Key: department_id

**R3: Norm_Course**

(course_code, course_name, department_id)

Primary Key: course_code

**R4: Norm_Offering**

(offering_id, course_code)

Primary Key: offering_id

**R5: Norm_Enrollment**

(student_id, offering_id, enrollment_date)

Primary Key: (student_id, offering_id)

### 4.4 Verification of BCNF

Each decomposed relation satisfies BCNF
under the stated functional dependencies.

In Norm_Student, student_id determines
the remaining attributes.

In Norm_Department, department_id determines
department_name.

In Norm_Course, course_code determines
course_name and department_id.

In Norm_Offering, offering_id determines
course_code.

In Norm_Enrollment, the composite key
(student_id, offering_id) determines
enrollment_date.

Therefore, every non-trivial functional
dependency in the decomposed relations
has a superkey as its determinant.

### 4.5 Data Population

The decomposed relations were populated
using INSERT INTO ... SELECT DISTINCT
statements.

SELECT DISTINCT eliminated duplicate
records when extracting student,
department, course, and offering data
from the original flat relation.

The original 20 enrollment records
were preserved in Norm_Enrollment.

---

## 5. Lossless Join Proof and SQL Verification

### 5.1 Lossless Join Property

A decomposition is lossless if the original
relation can be reconstructed by joining the
decomposed relations without losing records
or generating spurious tuples.

For a binary decomposition of R into R1 and R2,
the decomposition is lossless if:

(R1 ∩ R2) → R1

or

(R1 ∩ R2) → R2

holds under the functional dependencies.

### 5.2 Step-by-Step Lossless Decomposition

The original relation R was decomposed into
five BCNF relations.

**Step 1: Separate student information**

Common attribute: student_id

Functional dependency:

student_id → student_number, student_name

Since student_id determines all attributes
of Norm_Student, this decomposition is lossless.

**Step 2: Separate department information**

Common attribute: department_id

Functional dependency:

department_id → department_name

Since department_id determines all attributes
of Norm_Department, this decomposition is lossless.

**Step 3: Separate course information**

Common attribute: course_code

Functional dependency:

course_code → course_name, department_id

Since course_code determines all attributes
of Norm_Course, this decomposition is lossless.

**Step 4: Separate offering information**

Common attribute: offering_id

Functional dependency:

offering_id → course_code

Since offering_id determines all attributes
of Norm_Offering, this decomposition is lossless.

The remaining relation is:

Norm_Enrollment(
    student_id,
    offering_id,
    enrollment_date
)

Each decomposition step satisfies the
lossless join condition.

Therefore, the complete decomposition
is lossless.

### 5.3 SQL Reconstruction

The decomposed tables were joined using
their corresponding key attributes:

- Norm_Enrollment.student_id = Norm_Student.student_id
- Norm_Enrollment.offering_id = Norm_Offering.offering_id
- Norm_Offering.course_code = Norm_Course.course_code
- Norm_Course.department_id = Norm_Department.department_id

The reconstructed relation contains
the same nine attributes as the original
Normalization_Flat relation.

### 5.4 SQL Verification Results

| Verification | Result |
|---|---:|
| Original flat relation rows | 20 |
| Reconstructed relation rows | 20 |
| Missing rows | 0 |
| Extra rows | 0 |

The SQL reconstruction returned exactly
20 records.

A bidirectional NOT EXISTS comparison
was performed to detect missing or
additional records.

Both comparisons returned zero rows
as their respective counts.

These results demonstrate that the
decomposition preserved the sample data
without introducing additional tuples.

### 5.5 Conclusion

The normalization case study successfully
decomposed the original nine-attribute
relation into five BCNF relations.

The decomposition satisfies the lossless
join property under the identified
functional dependencies.

SQL verification confirmed that the
original 20 records could be reconstructed
without missing or additional records.

The resulting design reduces redundancy
and helps prevent insertion, update,
and deletion anomalies.

---

## 6. BCNF Analysis of the Final Database Schema

The final Course Performance Management System
database contains 13 main tables.

Each relation is evaluated using its primary keys,
candidate keys, and functional dependencies.

### 6.1 User

Attributes:
user_id, first_name, last_name, email, password_hash

Primary Key: user_id

Alternate Candidate Key: email

Functional Dependencies:

FD1:
user_id → first_name, last_name, email, password_hash

FD2:
email → user_id, first_name, last_name, password_hash

BCNF Analysis:

Both user_id and email are candidate keys.

Therefore, the determinants of the identified
non-trivial functional dependencies are superkeys.

BCNF Status: Satisfied.

### 6.2 Student

Attributes:
user_id, student_number, admission_year

Primary Key: user_id

Alternate Candidate Key: student_number

Foreign Key:
user_id references User(user_id)

Functional Dependencies:

FD1:
user_id → student_number, admission_year

FD2:
student_number → user_id, admission_year

BCNF Analysis:

Both user_id and student_number are candidate keys.

The user_id attribute uniquely identifies a student
record and also establishes a one-to-one relationship
with the User table.

The student_number attribute is unique for every
student.

Therefore, every identified non-trivial functional
dependency has a superkey as its determinant.

BCNF Status: Satisfied.


### 6.3 Instructor

Attributes:
user_id, employee_number, academic_title

Primary Key: user_id

Alternate Candidate Key: employee_number

Foreign Key:
user_id references User(user_id)

Functional Dependencies:

FD1:
user_id → employee_number, academic_title

FD2:
employee_number → user_id, academic_title

BCNF Analysis:

Both user_id and employee_number are candidate keys.

The user_id attribute uniquely identifies an
instructor record and establishes a one-to-one
relationship with the User table.

The employee_number attribute uniquely identifies
each instructor.

Therefore, every identified non-trivial functional
dependency has a superkey as its determinant.

BCNF Status: Satisfied.

### 6.4 Department

Attributes:
department_id, department_name, department_code

Primary Key: department_id

Alternate Candidate Keys:
department_name, department_code

Functional Dependencies:

FD1:
department_id → department_name, department_code

FD2:
department_name → department_id, department_code

FD3:
department_code → department_id, department_name

BCNF Analysis:

The primary key and both alternate candidate keys
uniquely identify each department.

Every identified non-trivial functional dependency
has a candidate key as its determinant.

BCNF Status: Satisfied.


### 6.5 Course

Attributes:
course_id, course_code, course_name, credits,
department_id

Primary Key: course_id

Alternate Candidate Key: course_code

Foreign Key:
department_id references Department(department_id)

Functional Dependencies:

FD1:
course_id → course_code, course_name,
            credits, department_id

FD2:
course_code → course_id, course_name,
              credits, department_id

BCNF Analysis:

Both course_id and course_code uniquely identify
each course.

The department name and department code are stored
in the Department table rather than being duplicated
in the Course table.

Under the stated business rules, all identified
non-trivial functional dependencies have candidate
keys as their determinants.

BCNF Status: Satisfied.


### 6.6 GradeScale

Attributes:
grade_scale_id, scale_name

Primary Key: grade_scale_id

Alternate Candidate Key: scale_name

Functional Dependencies:

FD1:
grade_scale_id → scale_name

FD2:
scale_name → grade_scale_id

BCNF Analysis:

Both grade_scale_id and scale_name uniquely identify
a grading scale.

Every non-trivial functional dependency has a
candidate key as its determinant.

BCNF Status: Satisfied.

### 6.7 CourseOffering

Attributes:
offering_id, course_id, academic_year, semester,
section_number, grade_scale_id

Primary Key: offering_id
Alternate Candidate Key:
(course_id, academic_year, semester, section_number)
Unique Constraint:
uq_course_offering
(course_id, academic_year, semester, section_number)

Foreign Keys:
course_id references Course(course_id)
grade_scale_id references GradeScale(grade_scale_id)

Functional Dependencies:

FD1:
offering_id → course_id, academic_year, semester,
              section_number, grade_scale_id

FD2:
(course_id, academic_year, semester, section_number)
            → offering_id, grade_scale_id

BCNF Analysis:

The offering_id attribute uniquely identifies
each course offering.

The combination of course_id, academic_year,
semester, and section_number also uniquely
identifies each course offering.

Both offering_id and the composite alternate
candidate key are superkeys.

The course and grading scale details are stored
in their respective relations.

Under the declared functional dependencies,
both offering_id and the composite alternate
candidate key determine all other attributes.

Therefore, the relation satisfies BCNF.

BCNF Status: Satisfied.


### 6.8 GradeCutoff

Attributes:
grade_scale_id, letter_grade, min_score, max_score

Primary Key:
(grade_scale_id, letter_grade)

Foreign Key:
grade_scale_id references GradeScale(grade_scale_id)

Functional Dependencies:

FD1:
(grade_scale_id, letter_grade) →
min_score, max_score

BCNF Analysis:

GradeCutoff is a weak entity whose records
are identified by the combination of the
grading scale and letter grade.

The composite primary key determines the
score boundaries for each letter grade.

Under the stated business rules, there are
no additional non-trivial dependencies
with non-superkey determinants.

BCNF Status: Satisfied.


### 6.9 Assessment

Attributes:
assessment_id, offering_id, assessment_name,
max_score, weight

Primary Key: assessment_id

Foreign Key:
offering_id references CourseOffering(offering_id)

Functional Dependencies:

FD1:
assessment_id → offering_id, assessment_name,
                max_score, weight

BCNF Analysis:

Each assessment is uniquely identified
by assessment_id.

Its offering, name, maximum score, and
weight depend on this primary key.

Under the stated functional dependencies,
all non-trivial determinants are superkeys.

BCNF Status: Satisfied.


### 6.10 Enrollment

Attributes:
enrollment_id, student_id, offering_id,
enrollment_date, enrollment_status

Primary Key: enrollment_id

Alternate Candidate Key:
(student_id, offering_id)

Foreign Keys:
student_id references Student(user_id)
offering_id references CourseOffering(offering_id)

Functional Dependencies:

FD1:
enrollment_id → student_id, offering_id,
                enrollment_date, enrollment_status

FD2:
(student_id, offering_id) →
enrollment_id, enrollment_date, enrollment_status

BCNF Analysis:

The enrollment_id attribute uniquely identifies
each enrollment.

The combination of student_id and offering_id
is also unique because a student can enroll
in a particular course offering only once.

Both determinants are candidate keys.

BCNF Status: Satisfied.


### 6.11 AssessmentScore

Attributes:
enrollment_id, assessment_id, score, graded_at

Primary Key:
(enrollment_id, assessment_id)

Foreign Keys:
enrollment_id references Enrollment(enrollment_id)
assessment_id references Assessment(assessment_id)

Functional Dependencies:

FD1:
(enrollment_id, assessment_id) → score, graded_at

BCNF Analysis:

Each assessment score belongs to a specific
enrollment and assessment.

The composite primary key uniquely identifies
the score record.

Under the stated business rules, score and
graded_at depend on the complete composite key.

BCNF Status: Satisfied.


### 6.12 TeachingAssignment

Attributes:
instructor_id, offering_id, assigned_at

Primary Key:
(instructor_id, offering_id)

Foreign Keys:
instructor_id references Instructor(user_id)
offering_id references CourseOffering(offering_id)

Functional Dependencies:

FD1:
(instructor_id, offering_id) → assigned_at

BCNF Analysis:

TeachingAssignment represents the many-to-many
relationship between instructors and course
offerings.

Each instructor-offering combination is unique.

The assignment timestamp depends on the
complete composite primary key.

BCNF Status: Satisfied.


### 6.13 AuditLog

Attributes:
audit_id, table_name, record_id, action_type,
old_value, new_value, changed_at, changed_by

Primary Key: audit_id

Functional Dependencies:

FD1:
audit_id → table_name, record_id, action_type,
           old_value, new_value, changed_at,
           changed_by

BCNF Analysis:

Each audit event is uniquely identified
by audit_id.

Multiple audit events may refer to the same
table and record. Therefore, record_id alone
is not a candidate key.

Under the stated functional dependencies,
audit_id determines all other attributes.

BCNF Status: Satisfied.


### 6.14 Overall Normalization Summary

The database contains 13 main relations.

| Relation | Primary Key | BCNF Status |
|---|---|---|
| User | user_id | Satisfied |
| Student | user_id | Satisfied |
| Instructor | user_id | Satisfied |
| Department | department_id | Satisfied |
| Course | course_id | Satisfied |
| GradeScale | grade_scale_id | Satisfied |
| CourseOffering | offering_id | Satisfied |
| GradeCutoff | grade_scale_id, letter_grade | Satisfied |
| Assessment | assessment_id | Satisfied |
| Enrollment | enrollment_id | Satisfied |
| AssessmentScore | enrollment_id, assessment_id | Satisfied |
| TeachingAssignment | instructor_id, offering_id | Satisfied |
| AuditLog | audit_id | Satisfied |

The BCNF assessment is based on the declared
functional dependencies and business rules.

Primary key and unique constraints support
the identified candidate keys.

Any additional business rules that introduce
new functional dependencies must be evaluated
separately.


The normalization case study demonstrates
how redundant data can be decomposed into
BCNF relations while preserving the original
information through lossless joins.

---

## 7. Final Conclusion

The Course Performance Management System
database was designed using relational
modeling and normalization principles.

A nine-attribute flat relation containing
20 records was used to demonstrate
functional dependencies, candidate keys,
attribute closure, BCNF violations,
and lossless decomposition.

The relation was decomposed into five
BCNF relations.

SQL verification produced the following results:

Original records: 20
Reconstructed records: 20
Missing records: 0
Extra records: 0

The 13 main database relations were also
evaluated against their stated functional
dependencies.

The resulting database design reduces
redundancy, improves consistency, and
supports reliable course performance
management.
