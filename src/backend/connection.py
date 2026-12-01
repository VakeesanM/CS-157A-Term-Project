"""Database connection for the whole app (data tier access).

Connection settings come from the .env file in the project root
(copy .envcopy to .env and fill it in). Every backend function calls
create_connection(), runs its parameterized SQL, and closes the connection.
"""
import os

from dotenv import load_dotenv
from mysql.connector import connect, Error

load_dotenv()

USER = os.getenv("MYSQL_USER")
PASSWORD = os.getenv("MYSQL_PASSWORD")
IP = os.getenv("MYSQL_IP")  # Default should be localhost.
DATABASE = os.getenv("MYSQL_DATABASE")
PORT = int(os.getenv("MYSQL_PORT") or 3306)


class DatabaseConnectionError(Exception):
    """Raised when the app can't reach MySQL, with a message safe to show users."""


def create_connection():
    """Open a new MySQL connection, or raise DatabaseConnectionError with a clear message."""
    try:
        return connect(host=IP, user=USER, password=PASSWORD, database=DATABASE, port=PORT)
    except Error as err:
        raise DatabaseConnectionError(
            f"Can't connect to the database at {IP}:{PORT} ({err.msg}). "
            "Check that MySQL is running, the settings in .env are correct, "
            "and that you ran: python sql-set-up/set_up.py"
        ) from err


def check_connection():
    """Return None if the database is reachable, else the error message to display."""
    try:
        create_connection().close()
        return None
    except DatabaseConnectionError as err:
        return str(err)
