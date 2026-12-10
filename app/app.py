
import os
import secrets
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

from dotenv import load_dotenv
from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session, abort, g, render_template_string
)
from pymysql.err import IntegrityError
from werkzeug.exceptions import HTTPException
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_connection

load_dotenv(
    os.path.join(os.path.dirname(__file__), "..", ".env"),
    override=True
)

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")

TEST_DATABASE = "course_performance_final"


def get_csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return session["csrf_token"]


def check_csrf():
    expected = session.get("csrf_token", "")
    supplied = request.form.get("csrf_token", "")

    if not expected or not secrets.compare_digest(expected, supplied):
        abort(400, description="Invalid form token.")


def valid_year(value):
    try:
        year = int(value)
    except (TypeError, ValueError):
        raise ValueError("Admission year must be a number.")

    if not 1900 <= year <= 2100:
        raise ValueError("Admission year must be between 1900 and 2100.")

    return year


def get_student(cursor, student_number):
    cursor.execute("""
        SELECT
            s.user_id,
            s.student_number,
            s.admission_year,
            u.first_name,
            u.last_name,
            u.email
        FROM Student s
        JOIN `User` u ON s.user_id = u.user_id
        WHERE s.student_number = %s
    """, (student_number,))

    return cursor.fetchone()


def require_test_database(connection):
    with connection.cursor() as cursor:
        cursor.execute("SELECT DATABASE() AS db_name")
        result = cursor.fetchone()

    if not result or result["db_name"] != TEST_DATABASE:
        abort(
            403,
            description="Student modifications are allowed only in the test database."
        )



def load_account(cursor, user_id):
    cursor.execute("""
        SELECT u.user_id, u.first_name, u.last_name, u.email,
               CASE
                   WHEN ad.user_id IS NOT NULL THEN 'Admin'
                   WHEN i.user_id IS NOT NULL THEN 'Instructor'
                   WHEN s.user_id IS NOT NULL THEN 'Student'
                   ELSE NULL
               END AS role
        FROM `User` u
        LEFT JOIN Admin ad ON ad.user_id = u.user_id
        LEFT JOIN Instructor i ON i.user_id = u.user_id
        LEFT JOIN Student s ON s.user_id = u.user_id
        WHERE u.user_id = %s
    """, (user_id,))
    return cursor.fetchone()


@app.before_request
def protect_routes():
    if request.endpoint in ("login", "static"):
        return None

    if request.endpoint is None:
        return None

    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("login"))

    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            account = load_account(cursor, user_id)
    finally:
        connection.close()

    if not account or not account["role"]:
        session.clear()
        return redirect(url_for("login"))

    g.current_user = account
    session["user_name"] = f"{account['first_name']} {account['last_name']}"
    session["role"] = account["role"]
    session["email"] = account["email"]
    if request.method == "GET":
        get_csrf_token()

    if request.endpoint in ("logout", "role_home"):
        return None

    if account["role"] == "Student" and request.endpoint == "student_details" and request.method in ("GET", "HEAD"):
        return None

    if request.endpoint in ("instructor_courses", "instructor_course_details"):
        if account["role"] != "Instructor":
            abort(403)
        return None

    if request.endpoint == "manage_offering" and account["role"] in ("Admin", "Instructor"):
        return None

    if account["role"] != "Admin":
        abort(403, description="This page is restricted to administrators.")

    return None


@app.context_processor
def inject_current_user():
    return {"current_user": getattr(g, "current_user", None)}


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("role_home"))

    if request.method == "POST":
        check_csrf()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = get_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT user_id, password_hash
                    FROM `User`
                    WHERE LOWER(email) = %s
                    LIMIT 1
                """, (email,))
                user = cursor.fetchone()
                valid = False
                if user:
                    try:
                        valid = check_password_hash(user["password_hash"], password)
                    except (ValueError, TypeError):
                        valid = False

                account = load_account(cursor, user["user_id"]) if valid else None
        finally:
            connection.close()

        if account and account["role"]:
            session.clear()
            session["user_id"] = account["user_id"]
            session["user_name"] = f"{account['first_name']} {account['last_name']}"
            session["role"] = account["role"]
            session["email"] = account["email"]
            session.permanent = False
            get_csrf_token()
            return redirect(url_for("role_home"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html", csrf_token=get_csrf_token(), title="Login")


@app.route("/logout", methods=["GET", "POST"])
def logout():
    if request.method == "GET":
        return render_template_string("""
            <!doctype html><html lang="en"><meta charset="utf-8">
            <title>Log Out | CPMS</title>
            <body style="font-family:Arial,sans-serif;max-width:420px;margin:12vh auto">
            <h2>Log out of CPMS?</h2>
            <form method="post">
              <input type="hidden" name="csrf_token" value="{{ csrf_token }}">
              <button type="submit" style="padding:12px 24px">Log Out</button>
            </form>
            <p><a href="{{ url_for('role_home') }}">Cancel</a></p>
            </body></html>
        """, csrf_token=get_csrf_token())
    check_csrf()
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


@app.route("/my-account")
def role_home():
    account = g.current_user
    if account["role"] == "Admin":
        return redirect(url_for("home"))
    if account["role"] == "Student":
        connection = get_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT student_number FROM Student WHERE user_id = %s", (account["user_id"],))
                student = cursor.fetchone()
        finally:
            connection.close()
        if not student:
            abort(403)
        return redirect(url_for("student_details", student_number=student["student_number"]))
    return redirect(url_for("instructor_courses"))



@app.route("/")
def home():
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS total FROM Student")
            total_students = cursor.fetchone()["total"]

            cursor.execute("SELECT COUNT(*) AS total FROM Course")
            total_courses = cursor.fetchone()["total"]

            cursor.execute("SELECT COUNT(*) AS total FROM Department")
            total_departments = cursor.fetchone()["total"]
    finally:
        connection.close()

    return render_template(
        "dashboard.html",
        title="Dashboard",
        page="dashboard",
        total_students=total_students,
        total_courses=total_courses,
        total_departments=total_departments
    )



@app.route("/students")
def students():
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    s.student_number,
                    u.first_name,
                    u.last_name,
                    s.admission_year
                FROM Student s
                JOIN `User` u ON s.user_id = u.user_id
                ORDER BY s.student_number
            """)

            student_list = cursor.fetchall()
    finally:
        connection.close()

    return render_template(
        "students.html",
        title="Students",
        page="students",
        students=student_list,
        csrf_token=get_csrf_token()
    )



@app.route("/courses")
def courses():
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    c.course_code,
                    c.course_name,
                    c.credits,
                    d.department_name
                FROM Course c
                JOIN Department d
                    ON c.department_id = d.department_id
                ORDER BY c.course_code
            """)

            course_list = cursor.fetchall()
    finally:
        connection.close()

    return render_template(
        "courses.html",
        title="Courses",
        page="courses",
        courses=course_list
    )



@app.route("/students/view/<student_number>")
def student_details(student_number):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            student = get_student(cursor, student_number)

            if g.current_user["role"] == "Student" and (not student or student["user_id"] != g.current_user["user_id"]):
                abort(403, description="You may only view your own academic records.")

            if student is None:
                abort(404)

            cursor.execute("""
                SELECT
                    e.enrollment_id,
                    e.enrollment_status,
                    e.enrollment_date,
                    co.offering_id,
                    co.grade_scale_id,
                    co.academic_year,
                    co.semester,
                    co.section_number,
                    c.course_code,
                    c.course_name,
                    c.credits
                FROM Enrollment e
                JOIN CourseOffering co
                    ON e.offering_id = co.offering_id
                JOIN Course c
                    ON co.course_id = c.course_id
                WHERE e.student_id = %s
                ORDER BY
                    co.academic_year DESC,
                    co.semester,
                    c.course_code
            """, (student["user_id"],))

            enrollments = cursor.fetchall()

            cursor.execute("""
                SELECT
                    e.enrollment_id,
                    a.assessment_id,
                    a.assessment_name,
                    a.max_score,
                    a.weight,
                    s.score,
                    s.graded_at
                FROM Enrollment e
                JOIN Assessment a
                    ON a.offering_id = e.offering_id
                LEFT JOIN AssessmentScore s
                    ON s.enrollment_id = e.enrollment_id
                    AND s.assessment_id = a.assessment_id
                WHERE e.student_id = %s
                ORDER BY e.enrollment_id, a.assessment_id
            """, (student["user_id"],))

            assessment_rows = cursor.fetchall()

            cursor.execute("""
                SELECT grade_scale_id, letter_grade, min_score, max_score
                FROM GradeCutoff
                ORDER BY grade_scale_id, min_score DESC
            """)
            cutoff_rows = cursor.fetchall()
    finally:
        connection.close()

    course_results = calculate_results(enrollments, assessment_rows, cutoff_rows)

    return render_template(
        "student_details.html",
        title="My Academic Performance" if g.current_user["role"] == "Student" else "Student Details",
        page="my_grades" if g.current_user["role"] == "Student" else "students",
        student=student,
        course_results=course_results
    )


def calculate_results(enrollments, assessment_rows, cutoff_rows):
    cutoffs_by_scale = defaultdict(list)
    for cutoff in cutoff_rows:
        cutoffs_by_scale[cutoff["grade_scale_id"]].append(cutoff)

    assessments_by_enrollment = defaultdict(list)

    for assessment in assessment_rows:
        assessments_by_enrollment[
            assessment["enrollment_id"]
        ].append(assessment)

    course_results = []

    for enrollment in enrollments:
        assessments = assessments_by_enrollment.get(
            enrollment["enrollment_id"], []
        )

        earned_weighted_points = Decimal("0")
        graded_weight = Decimal("0")
        total_weight = Decimal("0")
        graded_count = 0

        for assessment in assessments:
            weight = Decimal(str(assessment["weight"]))
            total_weight += weight

            if assessment["score"] is not None:
                score = Decimal(str(assessment["score"]))
                max_score = Decimal(str(assessment["max_score"]))

                earned_weighted_points += (
                    score / max_score
                ) * weight

                graded_weight += weight
                graded_count += 1

        weighted_score = None
        letter_grade = None
        pass_status = None

        if assessments and total_weight == 100 and graded_count == len(assessments):
            score_decimal = (
                earned_weighted_points / total_weight * Decimal("100")
            ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            weighted_score = float(score_decimal)

            for cutoff in cutoffs_by_scale.get(enrollment["grade_scale_id"], []):
                if (Decimal(str(cutoff["min_score"])) <= score_decimal
                        <= Decimal(str(cutoff["max_score"]))):
                    letter_grade = cutoff["letter_grade"]
                    pass_status = "FAIL" if letter_grade == "FF" else "PASS"
                    break

        course_results.append({
            "course": enrollment,
            "assessments": assessments,
            "weighted_score": weighted_score,
            "letter_grade": letter_grade,
            "pass_status": pass_status,
            "graded_count": graded_count,
            "assessment_count": len(assessments),
            "total_weight": float(total_weight)
        })

    return course_results


@app.get("/instructor/courses")
def instructor_courses():
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT co.offering_id, co.academic_year, co.semester,
                       co.section_number, c.course_code, c.course_name, c.credits,
                       (SELECT COUNT(*) FROM Enrollment e WHERE e.offering_id = co.offering_id) AS student_count
                FROM TeachingAssignment ta
                JOIN CourseOffering co ON co.offering_id = ta.offering_id
                JOIN Course c ON c.course_id = co.course_id
                WHERE ta.instructor_id = %s
                ORDER BY co.academic_year DESC, co.semester, c.course_code
            """, (g.current_user["user_id"],))
            offerings = cursor.fetchall()
    finally:
        connection.close()
    return render_template("instructor_courses.html", title="My Courses", page="my_courses", offerings=offerings)


@app.get("/instructor/courses/<int:offering_id>")
def instructor_course_details(offering_id):
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT co.offering_id, co.grade_scale_id, co.academic_year, co.semester,
                       co.section_number, c.course_code, c.course_name
                FROM TeachingAssignment ta
                JOIN CourseOffering co ON co.offering_id = ta.offering_id
                JOIN Course c ON c.course_id = co.course_id
                WHERE ta.instructor_id = %s AND co.offering_id = %s
            """, (g.current_user["user_id"], offering_id))
            offering = cursor.fetchone()
            if not offering:
                abort(403, description="You may only view your assigned courses.")
            cursor.execute("""
                SELECT e.enrollment_id, e.enrollment_status, s.student_number,
                       u.first_name, u.last_name, co.grade_scale_id
                FROM Enrollment e
                JOIN Student s ON s.user_id = e.student_id
                JOIN `User` u ON u.user_id = s.user_id
                JOIN CourseOffering co ON co.offering_id = e.offering_id
                JOIN TeachingAssignment ta ON ta.offering_id = e.offering_id
                WHERE e.offering_id = %s AND ta.instructor_id = %s
                ORDER BY s.student_number
            """, (offering_id, g.current_user["user_id"]))
            enrollments = cursor.fetchall()
            cursor.execute("""
                SELECT assessment_id, assessment_name, max_score, weight
                FROM Assessment WHERE offering_id = %s ORDER BY assessment_id
            """, (offering_id,))
            assessments = cursor.fetchall()
            cursor.execute("""
                SELECT e.enrollment_id, a.assessment_id, a.assessment_name,
                       a.max_score, a.weight, sc.score, sc.graded_at
                FROM Enrollment e
                JOIN TeachingAssignment ta ON ta.offering_id = e.offering_id
                JOIN Assessment a ON a.offering_id = e.offering_id
                LEFT JOIN AssessmentScore sc ON sc.enrollment_id = e.enrollment_id
                    AND sc.assessment_id = a.assessment_id
                WHERE e.offering_id = %s AND ta.instructor_id = %s
                ORDER BY e.enrollment_id, a.assessment_id
            """, (offering_id, g.current_user["user_id"]))
            assessment_rows = cursor.fetchall()
            cursor.execute("""
                SELECT grade_scale_id, letter_grade, min_score, max_score
                FROM GradeCutoff WHERE grade_scale_id = %s ORDER BY min_score DESC
            """, (offering["grade_scale_id"],))
            cutoffs = cursor.fetchall()
    finally:
        connection.close()
    results = calculate_results(enrollments, assessment_rows, cutoffs)
    for result in results:
        result["scores"] = {a["assessment_id"]: a["score"] for a in result["assessments"]}
    return render_template("instructor_course_details.html", title="Course Details", page="my_courses",
                           offering=offering, assessments=assessments, results=results)



@app.route("/students/add", methods=["GET", "POST"])
def add_student():
    if request.method == "POST":
        check_csrf()

        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        email = request.form.get("email", "").strip()
        student_number = request.form.get("student_number", "").strip()
        year_text = request.form.get("admission_year", "").strip()
        password = request.form.get("password", "")

        if not all([
            first_name, last_name, email,
            student_number, year_text
        ]):
            flash("All fields are required.", "danger")
        else:
            try:
                year = valid_year(year_text)
                if len(password) < 12:
                    raise ValueError("Password must contain at least 12 characters.")

                connection = get_connection()

                try:
                    require_test_database(connection)
                    connection.begin()

                    try:
                        with connection.cursor() as cursor:
                            cursor.execute("""
                                INSERT INTO `User`
                                    (first_name, last_name, email, password_hash)
                                VALUES (%s, %s, %s, %s)
                            """, (
                                first_name,
                                last_name,
                                email,
                                generate_password_hash(password)
                            ))

                            user_id = cursor.lastrowid

                            cursor.execute("""
                                INSERT INTO Student
                                    (user_id, student_number, admission_year)
                                VALUES (%s, %s, %s)
                            """, (
                                user_id,
                                student_number,
                                year
                            ))

                        connection.commit()

                    except Exception:
                        connection.rollback()
                        raise

                finally:
                    connection.close()

                flash("Student added successfully.", "success")
                return redirect(url_for("students"))

            except ValueError as error:
                flash(str(error), "danger")

            except IntegrityError:
                flash(
                    "Student number or email already exists.",
                    "danger"
                )

    return render_template(
        "student_form.html",
        title="Add Student",
        page="students",
        form_title="Add New Student",
        form_description="Create a new student record.",
        submit_label="Add Student",
        student=None,
        editing=False,
        csrf_token=get_csrf_token()
    )



@app.route(
    "/students/edit/<student_number>",
    methods=["GET", "POST"]
)
def edit_student(student_number):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            student = get_student(cursor, student_number)

        if student is None:
            abort(404)

        if request.method == "POST":
            check_csrf()
            require_test_database(connection)

            first_name = request.form.get(
                "first_name", ""
            ).strip()

            last_name = request.form.get(
                "last_name", ""
            ).strip()

            year_text = request.form.get(
                "admission_year", ""
            ).strip()

            if not first_name or not last_name:
                flash(
                    "First name and last name are required.",
                    "danger"
                )
            else:
                try:
                    year = valid_year(year_text)

                    connection.begin()

                    try:
                        with connection.cursor() as cursor:
                            cursor.execute("""
                                UPDATE `User`
                                SET first_name = %s,
                                    last_name = %s
                                WHERE user_id = %s
                            """, (
                                first_name,
                                last_name,
                                student["user_id"]
                            ))

                            cursor.execute("""
                                UPDATE Student
                                SET admission_year = %s
                                WHERE user_id = %s
                            """, (
                                year,
                                student["user_id"]
                            ))

                        connection.commit()

                    except Exception:
                        connection.rollback()
                        raise

                    flash(
                        "Student updated successfully.",
                        "success"
                    )

                    return redirect(
                        url_for(
                            "student_details",
                            student_number=student_number
                        )
                    )

                except ValueError as error:
                    flash(str(error), "danger")

        return render_template(
            "student_form.html",
            title="Edit Student",
            page="students",
            form_title="Edit Student",
            form_description="Update student information.",
            submit_label="Save Changes",
            student=student,
            editing=True,
            csrf_token=get_csrf_token()
        )

    finally:
        connection.close()



@app.route(
    "/students/delete/<student_number>",
    methods=["POST"]
)
def delete_student(student_number):
    check_csrf()

    connection = get_connection()

    try:
        require_test_database(connection)
        connection.begin()

        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT user_id
                FROM Student
                WHERE student_number = %s
                FOR UPDATE
            """, (student_number,))

            student = cursor.fetchone()

            if student is None:
                connection.rollback()
                abort(404)

            user_id = student["user_id"]

            cursor.execute("""
                SELECT COUNT(*) AS total
                FROM Enrollment
                WHERE student_id = %s
            """, (user_id,))

            enrollment_count = cursor.fetchone()["total"]

            if enrollment_count > 0:
                connection.rollback()

                flash(
                    "Deletion blocked: this student has "
                    "enrollments. Course records are protected.",
                    "danger"
                )

                return redirect(url_for("students"))

            cursor.execute("""
                DELETE FROM Student
                WHERE user_id = %s
            """, (user_id,))

            cursor.execute("""
                DELETE FROM `User`
                WHERE user_id = %s
            """, (user_id,))

        connection.commit()

        flash(
            "Student deleted successfully.",
            "success"
        )

    except HTTPException:
        # abort(404) above must reach the user as a real 404
        connection.rollback()
        raise

    except IntegrityError:
        connection.rollback()

        flash(
            "Deletion blocked: related database records exist.",
            "danger"
        )

    except Exception:
        connection.rollback()
        app.logger.exception("Delete failed.")

        flash(
            "Deletion failed. Check the terminal.",
            "danger"
        )

    finally:
        connection.close()

    return redirect(url_for("students"))


from management import register
register(app, check_csrf, require_test_database, calculate_results)

if __name__ == "__main__":
    # debug mode only for local development, turn it on with FLASK_DEBUG=1
    app.run(debug=os.getenv("FLASK_DEBUG") == "1", host="127.0.0.1")
