"""Login: checks an email and password against the Accounts table.

Passwords are stored only as argon2 hashes; the plain password is verified
against the hash and never stored or returned.
"""
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from backend.connection import create_connection

hasher = PasswordHasher()


def valid_email(email, conn):
    """True if exactly one account uses this email."""
    query = "Select COUNT(Email) AS Count FROM Accounts WHERE Email = %s"

    with conn.cursor() as cursor:
        cursor.execute(query, (email,))
        result = cursor.fetchone()

    return result[0] == 1


def sign_in(email, password):
    """Return [AccountID, Role] when the login is correct, otherwise None."""
    conn = create_connection()
    try:
        if not valid_email(email, conn):
            return None

        query = "Select AccountID, PasswordHash, Role FROM Accounts WHERE Email = %s"
        with conn.cursor() as cursor:
            cursor.execute(query, (email,))
            result = cursor.fetchone()
    finally:
        conn.close()  # always close, even if a query fails

    try:
        hasher.verify(result[1], password)
        return [result[0], result[2]]
    except VerifyMismatchError:
        return None
