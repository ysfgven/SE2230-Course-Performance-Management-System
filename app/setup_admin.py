
from getpass import getpass

from db import get_connection
from werkzeug.security import generate_password_hash

TEST_DB = "course_performance_final"
ADMIN_EMAIL = "admin@example.com"

password = getpass("Enter admin password: ")
confirm = getpass("Confirm admin password: ")

if len(password) < 12:
    raise ValueError("Password must contain at least 12 characters.")

if password != confirm:
    raise ValueError("Passwords do not match.")

connection = get_connection()

try:
    with connection.cursor() as cursor:
        cursor.execute("SELECT DATABASE() AS db_name")
        db_name = cursor.fetchone()["db_name"]

        if db_name != TEST_DB:
            raise RuntimeError("Wrong database. No changes made.")

        cursor.execute(
            "SELECT user_id FROM `User` WHERE email = %s",
            (ADMIN_EMAIL,)
        )

        if cursor.fetchone():
            raise RuntimeError("Admin email already exists.")

        cursor.execute("SELECT COUNT(*) AS total FROM Admin")
        if cursor.fetchone()["total"] != 0:
            raise RuntimeError("Admin account already exists.")

    connection.begin()

    with connection.cursor() as cursor:
        cursor.execute("""
            INSERT INTO `User`
                (first_name, last_name, email, password_hash)
            VALUES (%s, %s, %s, %s)
        """, (
            "System",
            "Administrator",
            ADMIN_EMAIL,
            generate_password_hash(password)
        ))

        admin_id = cursor.lastrowid

        cursor.execute(
            "INSERT INTO Admin (user_id) VALUES (%s)",
            (admin_id,)
        )

    connection.commit()
    print("SUCCESS: Admin account created.")
    print("Email:", ADMIN_EMAIL)

except Exception:
    connection.rollback()
    raise

finally:
    connection.close()
