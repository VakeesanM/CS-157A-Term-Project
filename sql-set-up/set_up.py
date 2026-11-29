"""Builds the School database from scratch.

Runs two SQL scripts in order:
  1. create_schema.sql   - drops/creates the database and all 6 tables with constraints
  2. initialize_data.sql - inserts the sample data (15+ rows per table)

Run from the project root:  python sql-set-up/set_up.py
WARNING: this deletes and rebuilds the School database, so all current data is reset.
"""
import os
import sys

from dotenv import load_dotenv
from mysql.connector import connect, Error

load_dotenv()

USER = os.getenv("MYSQL_USER")
PASSWORD = os.getenv("MYSQL_PASSWORD")
IP = os.getenv("MYSQL_IP")  # Default should be localhost.
DATABASE = os.getenv("MYSQL_DATABASE")
PORT = int(os.getenv("MYSQL_PORT") or 3306)

# Paths are built from this file's folder, so the script works from any working directory.
SQL_DIR = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = ["create_schema.sql", "initialize_data.sql"]


def read_sql_file(path):
    """Read a .sql file and return its statements, skipping '--' comment lines."""
    with open(path, "r", encoding="utf-8") as file:
        lines = [line for line in file if not line.strip().startswith("--")]
    statements = []
    for statement in "".join(lines).split(";"):
        statement = " ".join(statement.split())  # collapse newlines, tabs and extra spaces
        if statement:
            statements.append(statement)
    return statements


def main():
    if not USER or not IP:
        sys.exit("Missing settings: copy .envcopy to .env and fill in MYSQL_IP, MYSQL_USER and MYSQL_PASSWORD.")

    # Connect without a database first, because create_schema.sql creates it.
    try:
        conn = connect(host=IP, user=USER, password=PASSWORD, port=PORT)
    except Error as err:
        sys.exit(f"Could not connect to MySQL at {IP}:{PORT} ({err.msg}). "
                 "Check that MySQL is running and the login in .env is correct.")

    try:
        with conn.cursor() as cursor:
            for script in SCRIPTS:
                print(f"Running {script} ...")
                for statement in read_sql_file(os.path.join(SQL_DIR, script)):
                    cursor.execute(statement)
                conn.commit()
    except Error as err:
        conn.rollback()
        sys.exit(f"Setup failed while running {script}: {err.msg}")
    finally:
        conn.close()

    print(f"Database '{DATABASE}' set up complete.")


if __name__ == "__main__":
    main()
