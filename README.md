# Course Performance Management System (CPMS)

SE2230 – Database Systems | Yaşar University | Section 2 | Project 9.7

Our SE2230 term project. Admins manage courses and enrollments, instructors enter scores and students see their grades. Built with Flask and MySQL.

## Features

- Administrator: manage students, instructors, courses, offerings, enrollments, assessments and teaching assignments; view reports and audit records.
- Instructor: view assigned courses and manage assessment scores.
- Student: view personal courses, grades and performance charts.
- Role-based access control, hashed passwords, database constraints and audit logging.
- Weighted assessment calculations and course-specific letter grade scales.

## Database design and SQL layer

- 14 relational tables with primary keys, foreign keys, UNIQUE, NOT NULL and CHECK constraints.
- BCNF normalization case study with nine attributes, 20 flat-table records, seven functional dependencies and two candidate keys.
- The flat table is split into five tables with INSERT ... SELECT DISTINCT. Joining them back gives the same 20 rows (0 missing, 0 extra).
- Enrollment (220 rows) and AssessmentScore (638 rows) are generated with a recursive CTE and INSERT ... SELECT.
- 15 documented SQL queries covering multi-table joins, outer joins, GROUP BY with HAVING, nested and correlated subqueries, NOT EXISTS, UNION, CTEs and grade calculations.
- Relational algebra expressions for Q01, Q06 and Q10 (in the final report).
- Three views: student assessment results, course statistics and public student information (excluding email and password hashes).
- One parameterized stored procedure and one weighted-contribution function.
- Five triggers: audit logging for score INSERT, UPDATE and DELETE (with assessment and acting user), and score validation on INSERT and UPDATE (maximum score and offering consistency).
- Two least-privilege MySQL roles with one test user each, separate from the application service account.
- Bonus: index on AssessmentScore(score) with EXPLAIN before and after (`09_index_bonus.sql`).

## Project documentation

| Phase | Deliverables |
| --- | --- |
| Phase 1 – Proposal and ER Design | Project proposal and conceptual ER diagram |
| Phase 2 – Schema and Normalization | Relational schema report, normalization report, MySQL Workbench model, schema, seed data and normalization scripts |
| Phase 3 – SQL Layer | SQL Layer Report, 15 queries, database objects, roles and verification results |
| Phase 4 – Final | `docs/report.pdf` (final report), `docs/er_diagram.png`, application |

Reports and diagrams are in `docs/`, SQL scripts are in `sql/`.

## Requirements

- Python 3
- MySQL Server 8.0.16 or newer (older versions ignore CHECK constraints; the EXCEPT check in 08 needs 8.0.31)
- Web browser
- We used VS Code and MySQL Workbench, but you only need MySQL Server running.

## Project structure

```text
SE2230_Final/
├── app/
│   ├── app.py
│   ├── db.py
│   ├── management.py
│   ├── setup_admin.py
│   ├── setup_demo_passwords.py
│   ├── static/
│   └── templates/
├── docs/
│   ├── report.pdf          final report
│   ├── report.docx         editable source of the report
│   ├── er_diagram.png      conceptual ER diagram
│   ├── SE2230_Conceptual_ER.drawio
│   ├── SE2230_Database_Model_Final.mwb
│   └── phases/             phase 1-3 deliverables
├── sql/
│   ├── 01_schema.sql           tables and constraints
│   ├── 02_data.sql             sample data
│   ├── 03_queries.sql          15 numbered queries
│   ├── 04_objects.sql          views, function, procedure, triggers
│   ├── 05_roles.sql            roles, test users, grants
│   ├── 06_app_permissions.sql  application account
│   ├── 07_verify.sql           row counts and object list
│   ├── 08_normalization.sql    normalization case study
│   └── 09_index_bonus.sql      index + EXPLAIN (bonus)
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation (Windows)

Start MySQL Server and connect as root (Workbench or the mysql command line).

### 1. Initialize the database

Run these scripts in this order (the database `course_performance_final` should not exist yet):

1. `sql/01_schema.sql`
2. `sql/02_data.sql`
3. `sql/04_objects.sql`
4. `sql/05_roles.sql`
5. `sql/06_app_permissions.sql` (see password instructions below)
6. `sql/08_normalization.sql` (normalization case study, creates the `Norm_*` tables)

If a script gives an error, stop and fix it first. To run everything again, drop the database first. `03_queries.sql` runs the 15 queries, `07_verify.sql` shows the row counts, and `09_index_bonus.sql` is the index test (run it last, it adds an index).

Before running 06, copy it somewhere outside the repo and replace `REPLACE_WITH_LOCAL_PASSWORD` with your own password for the app account (`cpms_final_app`@`localhost`). Run the copy as root and don't commit it.

### 2. Configure the application

In PowerShell, from the project root:

```powershell
Copy-Item .env.example .env
```

Edit `.env` with your local settings:

```dotenv
DB_HOST=localhost
DB_PORT=3306
DB_USER=cpms_final_app
DB_PASSWORD=REPLACE_WITH_LOCAL_PASSWORD
DB_NAME=course_performance_final
```

Write the same password you used in step 1. `.env` is in `.gitignore`, so it is not committed.

### 3. Install dependencies

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

On macOS / Linux: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt` (then use `.venv/bin/python` in the next steps).

### 4. Create demo credentials and administrator

```powershell
.\.venv\Scripts\python.exe app/setup_demo_passwords.py
.\.venv\Scripts\python.exe app/setup_admin.py
```

Run them once, in this order. setup_admin.py asks for an admin password (at least 12 characters).

### 5. Start the application

```powershell
.\.venv\Scripts\python.exe app/app.py
```

Open http://127.0.0.1:5000 in your browser. Stop it with Ctrl+C. Bootstrap is served from `app/static/vendor`, so no internet is needed. Debug mode is off by default; set `FLASK_DEBUG=1` to turn it on while developing.

## Demo accounts

| Role | Email | Password |
| --- | --- | --- |
| Administrator | admin@example.com | Locally chosen password |
| Instructor | instructor1@example.com through instructor20@example.com | Instructor123! |
| Student | student1@example.com through student30@example.com | Student123! |

These are demo passwords, only for testing on your own computer.

## MySQL roles and permissions

| Role | Granted privileges |
| --- | --- |
| `cpms_final_viewer` | SELECT on `vw_public_student_info` and `vw_course_statistics` |
| `cpms_final_grade_editor` | SELECT on `vw_student_assessment_results` and `AssessmentScore`; UPDATE on `AssessmentScore.score` and `graded_at` only |

Neither role has direct access to the `User` table or DELETE privileges. These MySQL roles are not the same as the admin/instructor/student roles in the app. `05_roles.sql` also creates one test account per role (`cpms_viewer_test` / `ViewerTest_2026!` and `cpms_editor_test` / `EditorTest_2026!`, local test passwords only). Connect with each account and run the allowed and denied statements listed at the end of `05_roles.sql`.

## Verification

Run `sql/07_verify.sql` as root to check the install. Right after 02_data.sql you should see:

| Entity | Count |
| --- | ---: |
| Students | 30 |
| Instructors | 20 |
| Departments | 20 |
| Courses | 22 |
| Course offerings | 22 |
| Enrollments | 220 (10 dropped) |
| Assessments | 64 |
| Assessment scores | 638 |
| Teaching assignments | 23 |
| Grade scales | 20 |
| Grade cutoffs | 180 |

The audit log starts empty before score updates.

### Completed tests

We ran these on a clean MySQL 8.0 install with the scripts in this repo (last run: 7 December 2026).

| Test | Result |
| --- | --- |
| Administrator, instructor and student application workflows | PASS |
| Normalization reconstruction and functional dependency checks | PASS |
| All 15 SQL queries | PASS |
| Injection test `' OR '1'='1` on login | PASS – rejected |
| Add-student transaction: COMMIT and ROLLBACK | PASS |
| Index bonus: EXPLAIN ALL (638 rows) → range (58 rows) | PASS |
| Three views | PASS |
| Weighted function (16, 20, 10) | PASS – 8.00 |
| Parameterized stored procedure | PASS |
| Audit triggers (INSERT / UPDATE / DELETE) | PASS |
| Invalid score UPDATE rejection | PASS |
| Mismatched offering INSERT rejection | PASS |
| Separate-account MySQL role permission checks | PASS |

Screenshots of these tests are in `docs/report.pdf`.

## Notes

Passwords and local settings are only in `.env`, which is not in the repo. The project is meant to run locally for the course, not on a real server.

## Project team

- Utku Candar – 21070001011
- Yusuf Güven – 24070006064
- Özgür Can Güngör – 21070001058
- Kaan Albayrak – 22070001021
