
from db import get_connection
from werkzeug.security import generate_password_hash

TEST_DB = "course_performance_final"

connection = get_connection()

try:
    with connection.cursor() as cursor:
        cursor.execute("SELECT DATABASE() AS db_name")
        current_db = cursor.fetchone()["db_name"]

        if current_db != TEST_DB:
            raise RuntimeError(
                f"Wrong database: {current_db}. No changes made."
            )

        cursor.execute("""
            SELECT user_id, email, password_hash
            FROM `User`
            ORDER BY user_id
        """)
        users = cursor.fetchall()

    if len(users) != 50:
        raise RuntimeError(
            f"Expected 50 users, found {len(users)}. No changes made."
        )

    if any(
        user["password_hash"] != "demo_hash_not_for_authentication"
        for user in users
    ):
        raise RuntimeError(
            "Some passwords are already configured. No changes made."
        )

    connection.begin()

    with connection.cursor() as cursor:
        for user in users:
            email = user["email"].lower()

            if email.startswith("student"):
                password = "Student123!"
            elif email.startswith("instructor"):
                password = "Instructor123!"
            else:
                raise RuntimeError(
                    f"Unexpected demo account: {email}"
                )

            password_hash = generate_password_hash(password)

            cursor.execute("""
                UPDATE `User`
                SET password_hash = %s
                WHERE user_id = %s
            """, (password_hash, user["user_id"]))

    connection.commit()
    print("SUCCESS: 50 demo passwords configured.")

except Exception:
    connection.rollback()
    raise

finally:
    connection.close()
