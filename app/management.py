"""Admin and instructor pages: courses, offerings, instructors, enrollments,
assessments, scores and reports.

Every query uses %s placeholders, user input is never put into the SQL text.
All changes run inside one transaction (see db(write=True) below), so if a
step fails the whole change is rolled back.
"""
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation

from flask import request, render_template, redirect, url_for, flash, abort, g
from pymysql.err import MySQLError
from werkzeug.security import generate_password_hash

from db import get_connection

LETTER_GRADES = ['AA', 'BA', 'BB', 'CB', 'CC', 'DC', 'DD', 'FD', 'FF']


def register(app, check_csrf, guard, calculate):

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------
    @contextmanager
    def db(write=False):
        """Open a connection. With write=True: check the CSRF token and the
        database name, start a transaction and COMMIT at the end.
        Any error -> ROLLBACK."""
        connection = get_connection()
        try:
            if write:
                check_csrf()
                guard(connection)
                connection.begin()
            with connection.cursor() as cursor:
                # the audit triggers read this variable to fill changed_by
                cursor.execute('SET @app_user_id = %s', (g.current_user['user_id'],))
                yield cursor
            if write:
                connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    def rows(cursor, sql, args=()):
        cursor.execute(sql, args)
        return cursor.fetchall()

    def field(name):
        value = request.form.get(name, '').strip()
        if not value:
            raise ValueError(f'{name} is required.')
        return value

    def number(name):
        try:
            return int(field(name))
        except ValueError:
            raise ValueError(f'{name} must be a whole number.')

    def decimal_field(name):
        try:
            value = Decimal(field(name))
        except InvalidOperation:
            raise ValueError(f'{name} must be a number.')
        if not value.is_finite() or value != value.quantize(Decimal('.01')):
            raise ValueError(f'{name} can have at most 2 decimals.')
        return value

    def password():
        p = field('password')
        if len(p) < 12:
            raise ValueError('Password must contain at least 12 characters.')
        return generate_password_hash(p)

    def mutate(change, endpoint, **kwargs):
        """Run change(cursor) in a transaction and show a message."""
        try:
            with db(write=True) as cursor:
                change(cursor)
            flash('Changes saved successfully.', 'success')
        except ValueError as error:
            flash('Change rejected: ' + str(error), 'danger')
        except MySQLError:
            app.logger.exception('Database change rejected')
            flash('Change rejected by database constraints or permissions. '
                  'Check server log.', 'danger')
        return redirect(url_for(endpoint, **kwargs))

    # ------------------------------------------------------------------
    # courses and offerings (admin)
    # ------------------------------------------------------------------
    @app.route('/manage/catalog', methods=['GET', 'POST'])
    def manage_catalog():
        if request.method == 'POST':
            def change(cursor):
                action = field('action')

                if action in ('course_add', 'course_edit'):
                    values = (field('course_code'), field('course_name'),
                              number('credits'), number('department_id'))
                    if action == 'course_add':
                        cursor.execute(
                            'INSERT INTO Course (course_code, course_name, credits, department_id) '
                            'VALUES (%s, %s, %s, %s)', values)
                    else:
                        cursor.execute(
                            'UPDATE Course SET course_code = %s, course_name = %s, credits = %s, '
                            'department_id = %s WHERE course_id = %s', values + (number('id'),))

                elif action == 'course_delete':
                    cursor.execute('DELETE FROM Course WHERE course_id = %s', (number('id'),))

                elif action == 'offering_add':
                    cursor.execute(
                        'INSERT INTO CourseOffering (course_id, academic_year, semester, '
                        'section_number, grade_scale_id) VALUES (%s, %s, %s, %s, %s)',
                        (number('course_id'), field('academic_year'), field('semester'),
                         number('section_number'), number('grade_scale_id')))

                elif action == 'offering_edit':
                    offering_id = number('id')
                    cursor.execute('SELECT offering_id FROM CourseOffering '
                                   'WHERE offering_id = %s FOR UPDATE', (offering_id,))
                    if not cursor.fetchone():
                        abort(404)
                    cursor.execute('SELECT COUNT(*) AS n FROM Enrollment WHERE offering_id = %s',
                                   (offering_id,))
                    if cursor.fetchone()['n']:
                        raise ValueError('Offering with enrollments cannot be reconfigured.')
                    cursor.execute(
                        'UPDATE CourseOffering SET course_id = %s, academic_year = %s, semester = %s, '
                        'section_number = %s, grade_scale_id = %s WHERE offering_id = %s',
                        (number('course_id'), field('academic_year'), field('semester'),
                         number('section_number'), number('grade_scale_id'), offering_id))

                elif action == 'offering_delete':
                    cursor.execute('DELETE FROM CourseOffering WHERE offering_id = %s', (number('id'),))

                else:
                    abort(400)

            return mutate(change, 'manage_catalog')

        with db() as cursor:
            courses = rows(cursor, 'SELECT * FROM Course ORDER BY course_code')
            departments = rows(cursor, 'SELECT * FROM Department ORDER BY department_name')
            scales = rows(cursor, 'SELECT * FROM GradeScale')
            offerings = rows(cursor, '''
                SELECT co.*, c.course_code, c.course_name
                FROM CourseOffering co
                JOIN Course c USING (course_id)
                ORDER BY c.course_code, co.section_number''')
        return render_template('manage_catalog.html', title='Course Management', page='catalog',
                               courses=courses, departments=departments, scales=scales,
                               offerings=offerings)

    # ------------------------------------------------------------------
    # instructors (admin)
    # ------------------------------------------------------------------
    @app.route('/manage/instructors', methods=['GET', 'POST'])
    def manage_instructors():
        if request.method == 'POST':
            def change(cursor):
                action = field('action')

                if action == 'add':
                    # two inserts in one transaction: User first, then Instructor
                    cursor.execute(
                        'INSERT INTO `User` (first_name, last_name, email, password_hash) '
                        'VALUES (%s, %s, %s, %s)',
                        (field('first_name'), field('last_name'), field('email').lower(), password()))
                    cursor.execute(
                        'INSERT INTO Instructor (user_id, employee_number, academic_title) '
                        'VALUES (%s, %s, %s)',
                        (cursor.lastrowid, field('employee_number'), field('academic_title')))
                    return

                user_id = number('id')
                cursor.execute('SELECT user_id FROM Instructor WHERE user_id = %s FOR UPDATE', (user_id,))
                if not cursor.fetchone():
                    abort(404)

                if action == 'edit':
                    cursor.execute(
                        'UPDATE `User` SET first_name = %s, last_name = %s, email = %s WHERE user_id = %s',
                        (field('first_name'), field('last_name'), field('email').lower(), user_id))
                    cursor.execute(
                        'UPDATE Instructor SET employee_number = %s, academic_title = %s WHERE user_id = %s',
                        (field('employee_number'), field('academic_title'), user_id))
                elif action == 'password':
                    cursor.execute('UPDATE `User` SET password_hash = %s WHERE user_id = %s',
                                   (password(), user_id))
                elif action == 'delete':
                    cursor.execute('DELETE FROM Instructor WHERE user_id = %s', (user_id,))
                    cursor.execute('DELETE FROM `User` WHERE user_id = %s', (user_id,))
                else:
                    abort(400)

            return mutate(change, 'manage_instructors')

        with db() as cursor:
            people = rows(cursor, '''
                SELECT i.*, u.first_name, u.last_name, u.email
                FROM Instructor i
                JOIN `User` u USING (user_id)
                ORDER BY employee_number''')
        return render_template('manage_instructors.html', title='Instructors', page='instructors',
                               people=people)

    @app.post('/manage/student-password')
    def student_password():
        def change(cursor):
            cursor.execute(
                'UPDATE `User` u JOIN Student s USING (user_id) '
                'SET u.password_hash = %s WHERE s.student_number = %s',
                (password(), field('student_number')))
        return mutate(change, 'students')

    # ------------------------------------------------------------------
    # one offering: enrollments, teachers, assessments, scores
    # ------------------------------------------------------------------
    def load_offering(cursor, offering_id, lock=False):
        """Return the offering, or stop with 404/403.
        Instructors can only open offerings they teach."""
        lock_sql = ' FOR UPDATE' if lock else ''
        cursor.execute('''
            SELECT co.*, c.course_code, c.course_name
            FROM CourseOffering co
            JOIN Course c USING (course_id)
            WHERE co.offering_id = %s''' + lock_sql, (offering_id,))
        offering = cursor.fetchone()
        if not offering:
            abort(404)

        role = g.current_user['role']
        if role == 'Instructor':
            cursor.execute('SELECT instructor_id FROM TeachingAssignment '
                           'WHERE offering_id = %s AND instructor_id = %s' + lock_sql,
                           (offering_id, g.current_user['user_id']))
            if not cursor.fetchone():
                abort(403)
        elif role != 'Admin':
            abort(403)
        return offering

    def change_enrollment(cursor, offering_id, action, is_admin):
        enrollment_id = number('enrollment_id')
        cursor.execute('SELECT * FROM Enrollment WHERE enrollment_id = %s AND offering_id = %s FOR UPDATE',
                       (enrollment_id, offering_id))
        enrollment = cursor.fetchone()
        if not enrollment:
            abort(403)

        if action in ('drop', 'restore', 'complete'):
            status = {'drop': 'Dropped', 'restore': 'Active', 'complete': 'Completed'}[action]
            cursor.execute('UPDATE Enrollment SET enrollment_status = %s WHERE enrollment_id = %s',
                           (status, enrollment_id))
            return

        if action == 'remove':
            cursor.execute('DELETE FROM Enrollment WHERE enrollment_id = %s', (enrollment_id,))
            return

        # action is 'score' or 'score_delete' -> only the instructor can grade
        if is_admin or enrollment['enrollment_status'] == 'Dropped':
            abort(403)

        assessment_id = number('assessment_id')
        cursor.execute('SELECT * FROM Assessment WHERE assessment_id = %s AND offering_id = %s FOR UPDATE',
                       (assessment_id, offering_id))
        assessment = cursor.fetchone()
        if not assessment:
            abort(403)

        cursor.execute('SELECT score FROM AssessmentScore '
                       'WHERE enrollment_id = %s AND assessment_id = %s FOR UPDATE',
                       (enrollment_id, assessment_id))
        old = cursor.fetchone()

        # the audit triggers write the AuditLog row for all three cases
        if action == 'score':
            score = decimal_field('score')
            if score < 0 or score > assessment['max_score']:
                raise ValueError(f"Score must be between 0 and {assessment['max_score']}.")
            if old:
                cursor.execute('UPDATE AssessmentScore SET score = %s, graded_at = NOW() '
                               'WHERE enrollment_id = %s AND assessment_id = %s',
                               (score, enrollment_id, assessment_id))
            else:
                cursor.execute('INSERT INTO AssessmentScore (enrollment_id, assessment_id, score, graded_at) '
                               'VALUES (%s, %s, %s, NOW())',
                               (enrollment_id, assessment_id, score))
        elif old:
            cursor.execute('DELETE FROM AssessmentScore WHERE enrollment_id = %s AND assessment_id = %s',
                           (enrollment_id, assessment_id))

    def change_assessment(cursor, offering_id, action):
        assessment_id = number('assessment_id') if action != 'assessment_add' else 0
        if assessment_id:
            cursor.execute('SELECT assessment_id FROM Assessment '
                           'WHERE assessment_id = %s AND offering_id = %s FOR UPDATE',
                           (assessment_id, offering_id))
            if not cursor.fetchone():
                abort(403)

        cursor.execute('''
            SELECT COUNT(*) AS n
            FROM AssessmentScore sc
            JOIN Assessment a USING (assessment_id)
            WHERE a.offering_id = %s''', (offering_id,))
        if cursor.fetchone()['n']:
            raise ValueError('Assessment structure is locked after grading begins.')

        if action == 'assessment_delete':
            cursor.execute('DELETE FROM Assessment WHERE assessment_id = %s', (assessment_id,))
            return

        weight = decimal_field('weight')
        maximum = decimal_field('max_score')
        if not 0 < weight <= 100 or not 0 < maximum <= 100:
            raise ValueError('Weight and maximum must be between 0 and 100.')

        cursor.execute('SELECT COALESCE(SUM(weight), 0) AS total FROM Assessment '
                       'WHERE offering_id = %s AND assessment_id <> %s', (offering_id, assessment_id))
        if cursor.fetchone()['total'] + weight > 100:
            raise ValueError('Total weight cannot exceed 100%.')

        if assessment_id:
            cursor.execute('UPDATE Assessment SET assessment_name = %s, max_score = %s, weight = %s '
                           'WHERE assessment_id = %s',
                           (field('assessment_name'), maximum, weight, assessment_id))
        else:
            cursor.execute('INSERT INTO Assessment (offering_id, assessment_name, max_score, weight) '
                           'VALUES (%s, %s, %s, %s)',
                           (offering_id, field('assessment_name'), maximum, weight))

    @app.route('/manage/offering/<int:oid>', methods=['GET', 'POST'])
    def manage_offering(oid):
        is_admin = g.current_user['role'] == 'Admin'

        if request.method == 'POST':
            def change(cursor):
                load_offering(cursor, oid, lock=True)
                action = field('action')

                if action == 'enroll':
                    cursor.execute(
                        "INSERT INTO Enrollment (student_id, offering_id, enrollment_date, enrollment_status) "
                        "VALUES (%s, %s, CURDATE(), 'Active')", (number('student_id'), oid))
                elif action in ('drop', 'remove', 'restore', 'complete', 'score', 'score_delete'):
                    change_enrollment(cursor, oid, action, is_admin)
                elif is_admin and action == 'assign':
                    cursor.execute('INSERT INTO TeachingAssignment (instructor_id, offering_id, assigned_at) '
                                   'VALUES (%s, %s, NOW())', (number('instructor_id'), oid))
                elif is_admin and action == 'unassign':
                    cursor.execute('DELETE FROM TeachingAssignment WHERE instructor_id = %s AND offering_id = %s',
                                   (number('instructor_id'), oid))
                elif is_admin and action in ('assessment_add', 'assessment_edit', 'assessment_delete'):
                    change_assessment(cursor, oid, action)
                else:
                    abort(403)

            return mutate(change, 'manage_offering', oid=oid)

        with db() as cursor:
            offering = load_offering(cursor, oid)
            not_enrolled = rows(cursor, '''
                SELECT s.user_id, s.student_number, u.first_name, u.last_name
                FROM Student s
                JOIN `User` u USING (user_id)
                WHERE NOT EXISTS (SELECT 1 FROM Enrollment e
                                  WHERE e.student_id = s.user_id AND e.offering_id = %s)
                ORDER BY s.student_number''', (oid,))
            enrollments = rows(cursor, '''
                SELECT e.*, s.student_number, u.first_name, u.last_name, co.grade_scale_id
                FROM Enrollment e
                JOIN Student s ON s.user_id = e.student_id
                JOIN `User` u ON u.user_id = s.user_id
                JOIN CourseOffering co USING (offering_id)
                WHERE e.offering_id = %s
                ORDER BY s.student_number''', (oid,))
            assessments = rows(cursor, 'SELECT * FROM Assessment WHERE offering_id = %s ORDER BY assessment_id',
                               (oid,))
            scores = rows(cursor, '''
                SELECT e.enrollment_id, a.*, sc.score, sc.graded_at
                FROM Enrollment e
                JOIN Assessment a ON a.offering_id = e.offering_id
                LEFT JOIN AssessmentScore sc ON sc.enrollment_id = e.enrollment_id
                                            AND sc.assessment_id = a.assessment_id
                WHERE e.offering_id = %s''', (oid,))
            cutoffs = rows(cursor, 'SELECT * FROM GradeCutoff WHERE grade_scale_id = %s ORDER BY min_score DESC',
                           (offering['grade_scale_id'],))
            if is_admin:
                instructors = rows(cursor, 'SELECT i.user_id, u.first_name, u.last_name '
                                           'FROM Instructor i JOIN `User` u USING (user_id)')
                assigned = rows(cursor, 'SELECT instructor_id FROM TeachingAssignment WHERE offering_id = %s',
                                (oid,))
            else:
                instructors, assigned = [], []

        results = calculate(enrollments, scores, cutoffs)
        total_weight = sum(a['weight'] for a in assessments)
        for result in results:
            result['scores'] = {a['assessment_id']: a['score'] for a in result['assessments']}

        graded = [r for r in results
                  if r['weighted_score'] is not None
                  and r['course']['enrollment_status'] != 'Dropped'
                  and total_weight == 100]
        distribution = {letter: sum(r['letter_grade'] == letter for r in graded) for letter in LETTER_GRADES}
        average = sum(r['weighted_score'] for r in graded) / len(graded) if graded else None

        return render_template('manage_offering.html', title='Offering Management',
                               page='catalog' if is_admin else 'my_courses',
                               o=offering, students=not_enrolled, results=results, assessments=assessments,
                               instructors=instructors, assigned={a['instructor_id'] for a in assigned},
                               admin=is_admin, total=total_weight, average=average,
                               passed=sum(r['pass_status'] == 'PASS' for r in graded),
                               graded_count=len(graded), distribution=distribution)

    # ------------------------------------------------------------------
    # reports (admin)
    # ------------------------------------------------------------------
    @app.get('/manage/reports')
    def manage_reports():
        with db() as cursor:
            offerings = rows(cursor, '''
                SELECT co.offering_id, c.course_code, c.course_name, co.section_number,
                       co.academic_year, co.semester, COUNT(e.enrollment_id) AS student_count
                FROM CourseOffering co
                JOIN Course c USING (course_id)
                LEFT JOIN Enrollment e USING (offering_id)
                GROUP BY co.offering_id, c.course_code, c.course_name, co.section_number,
                         co.academic_year, co.semester
                ORDER BY c.course_code''')
            audit = rows(cursor, 'SELECT * FROM AuditLog ORDER BY audit_id DESC LIMIT 100')
        return render_template('manage_reports.html', title='Reports', page='reports',
                               offerings=offerings, audit=audit)
