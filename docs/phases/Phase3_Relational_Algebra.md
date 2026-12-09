# Phase 3 – Relational Algebra

**SE 2230 – Database Systems**  
**Project:** Course Performance Management System

This document provides relational algebra expressions corresponding to three SQL queries implemented in `03_queries.sql`.

## Query 01 – Multi-Table JOIN

**Question:** Which students are enrolled in which courses?

**Relational Algebra:**

Let:

\[
R_1 = Enrollment \bowtie_{Enrollment.student\_id=Student.user\_id} Student
\]

\[
R_2 = R_1 \bowtie_{Student.user\_id=User.user\_id} User
\]

\[
R_3 = R_2 \bowtie_{Enrollment.offering\_id=CourseOffering.offering\_id} CourseOffering
\]

\[
R_4 = R_3 \bowtie_{CourseOffering.course\_id=Course.course\_id} Course
\]

The final result is:

\[
\pi_{student\_number,\ first\_name,\ last\_name,\ course\_code,\ course\_name,\ enrollment\_status}(R_4)
\]

This expression joins enrollment, student, user, course offering, and course relations, then projects the required attributes.

## Query 06 – GROUP BY and HAVING

**Question:** Which course offerings have more than five enrollments?

**Relational Algebra (Extended):**

First, join the relevant relations:

\[
R_1 = CourseOffering \bowtie_{CourseOffering.course\_id=Course.course\_id} Course
\]

\[
R_2 = R_1 \bowtie_{CourseOffering.offering\_id=Enrollment.offering\_id} Enrollment
\]

Group enrollments by course offering and course code:

\[
R_3 = \gamma_{offering\_id,\ course\_code;\ COUNT(enrollment\_id)\rightarrow student\_count}(R_2)
\]

Select offerings with more than five students:

\[
\sigma_{student\_count>5}(R_3)
\]

This expression uses extended relational algebra to represent SQL aggregation and the HAVING condition.

## Query 10 – NOT EXISTS

**Question:** Which students have never enrolled in any course?

**Relational Algebra:**

Find the students who have at least one enrollment:

\[
E = \pi_{student\_id}(Enrollment)
\]

Find the student IDs that do not appear in enrollments:

\[
N = \pi_{user\_id}(Student)-\rho_{user\_id\leftarrow student\_id}(E)
\]

Join these students with their user information:

\[
R = (N \bowtie_{N.user\_id=Student.user\_id} Student)
\bowtie_{Student.user\_id=User.user\_id} User
\]

The final result is:

\[
\pi_{student\_number,\ first\_name,\ last\_name}(R)
\]

This expression uses set difference to represent the SQL NOT EXISTS condition.

## Relational Algebra Operators

| Symbol | Meaning |
|---|---|
| π | Projection |
| σ | Selection |
| ⋈ | Join |
| γ | Grouping and aggregation |
| − | Set difference |
| ρ | Rename |

**Note:** SQL `ORDER BY` clauses are omitted because classical relational algebra does not define tuple ordering.

## Conclusion

Three SQL queries have been represented using relational algebra:

1. Q01 – Multi-table joins and projection
2. Q06 – Grouping, aggregation, and selection
3. Q10 – Set difference and joins

These expressions demonstrate how SQL operations can be expressed using relational algebra.