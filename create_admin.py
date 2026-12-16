import getpass
import os

import mysql.connector
from werkzeug.security import generate_password_hash


def main():
    email = input("Administrator email: ").strip().lower()
    password = getpass.getpass("Administrator password: ")
    if not email or len(password) < 12:
        raise SystemExit("Enter an email and a password of at least 12 characters.")

    connection = mysql.connector.connect(
        host=os.environ.get("MYSQL_HOST", "127.0.0.1"),
        port=int(os.environ.get("MYSQL_PORT", "3306")),
        user=os.environ.get("MYSQL_USER", "cricket_app"),
        password=os.environ.get("MYSQL_PASSWORD", ""),
        database=os.environ.get("MYSQL_DATABASE", "cricket_academy"),
    )
    try:
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO users (email, password_hash, role) VALUES (%s, %s, 'admin')",
            (email, generate_password_hash(password)),
        )
        connection.commit()
        print(f"Administrator account created for {email}.")
    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    main()
