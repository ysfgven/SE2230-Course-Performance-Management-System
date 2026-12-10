
import os
from pathlib import Path

import pymysql
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

def get_connection():
    return pymysql.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=5
    )


if __name__ == "__main__":
    try:
        connection = get_connection()

        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS total FROM Student")
            result = cursor.fetchone()

        print("MySQL connection successful!")
        print("Total students:", result["total"])

        connection.close()

    except pymysql.MySQLError as error:
        print("MySQL connection failed!")
        print("Error code:", error.args[0] if error.args else "Unknown")
        print("Error details:", error)
