"""Admin-side database functions: SELECT / INSERT / UPDATE / DELETE with
parameterized SQL through mysql-connector-python (no ORM).

Write functions return (success: bool, message: str) so the UI can show a
confirmation or a clear error.
"""
from argon2 import PasswordHasher
from mysql.connector import Error, IntegrityError

from backend.connection import create_connection
from backend.student import format_time

hasher = PasswordHasher()
VALID_GRADES = ["A+", "A", "A-", "B+", "B", "B-", "C+", "C", "C-", "D+", "D", "D-", "F", "CR", "NC", "W"]


# ---------- shared helpers ----------

def _select(query, params=()):
    conn = create_connection()
    try:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(query, params)
            rows = cursor.fetchall()
        for row in rows:
            for key in ("StartTime", "EndTime"):
                if key in row and row[key] is not None:
                    row[key] = format_time(row[key])
        return rows
    finally:
        conn.close()


def _write(query, params, success_message, not_found_message="Nothing was changed."):
    conn = create_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(query, params)
            changed = cursor.rowcount
        conn.commit()
        return (True, success_message) if changed else (False, not_found_message)
    except IntegrityError as err:
        conn.rollback()
        return False, _integrity_message(err)
    except Error as err:
        conn.rollback()
        return False, _error_message(err)
    finally:
        conn.close()


def _integrity_message(err):
    if err.errno == 1062:
        return "That value already exists (must be unique)."
    if err.errno == 1451:
        return "Can't delete it: other records still reference it."
    if err.errno == 1452:
        return "A referenced record (course, professor, student or section) doesn't exist."
    if err.errno in (3819, 4025):
        return _error_message(err)
    return f"Constraint error: {err.msg}"


def _error_message(err):
    if err.errno in (3819, 4025):  # CHECK constraint failed (MySQL / MariaDB)
        return "Invalid value: it breaks a table rule (e.g. units/capacity must be positive, end time after start time)."
    return f"Database error: {err.msg}"


# ---------- courses ----------

def list_courses():
    return _select("SELECT CourseID, CourseCode, CourseTitle, Units FROM Courses ORDER BY CourseCode")


def add_course(code, title, units):
    if units == 0:
        return False,  "Units must be greater than zero."
    return _write("INSERT INTO Courses (CourseCode, CourseTitle, Units) VALUES (%s, %s, %s)",
                  (code.strip(), title.strip(), units), f"Added course {code.strip()}.")


def edit_course(course_id, code, title, units):
    return _write("UPDATE Courses SET CourseCode = %s, CourseTitle = %s, Units = %s WHERE CourseID = %s",
                  (code.strip(), title.strip(), units, course_id), "Course updated.",
                  "No changes were made.")


def delete_course(course_id):
    """Permanent DELETE; the foreign key from Sections blocks it if the course is in use."""
    return _write("DELETE FROM Courses WHERE CourseID = %s", (course_id,), "Course deleted.",
                  "That course no longer exists.")


# ---------- professors ----------

def list_professors():
    return _select("SELECT ProfessorID, FullName, Department, Email FROM Professors ORDER BY FullName")


def add_professor(full_name, department, email):
    return _write("INSERT INTO Professors (FullName, Department, Email) VALUES (%s, %s, %s)",
                  (full_name.strip(), department.strip(), email.strip().lower()),
                  f"Added professor {full_name.strip()}.")


# ---------- students ----------

def list_students():
    return _select("""
        SELECT s.StudentID, s.FullName, s.Major, a.Email
        FROM Students s JOIN Accounts a ON a.AccountID = s.AccountID
        ORDER BY s.FullName
    """)


def get_student_info(student_id):
    """Profile plus enrollment counts. Never returns the password hash."""
    rows = _select("""
        SELECT s.StudentID, s.FullName, s.Major, a.Email,
               SUM(e.Status = 'ENROLLED') AS CurrentlyEnrolled,
               SUM(e.Status = 'COMPLETED') AS Completed,
               SUM(e.Status = 'DROPPED') AS Dropped
        FROM Students s
        JOIN Accounts a ON a.AccountID = s.AccountID
        LEFT JOIN Enrollments e ON e.StudentID = s.StudentID
        WHERE s.StudentID = %s
        GROUP BY s.StudentID, s.FullName, s.Major, a.Email
    """, (student_id,))
    if not rows:
        return None
    info = rows[0]
    for key in ("CurrentlyEnrolled", "Completed", "Dropped"):
        info[key] = int(info[key] or 0)
    return info


def add_student(email, password, full_name, major):
    """Create the login account and the student row together (one transaction)."""
    email = email.strip().lower()
    if not email.endswith("@school.edu"):
        return False, "Email must be a @school.edu address."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."
    conn = create_connection()
    try:
        conn.start_transaction()
        with conn.cursor() as cursor:
            cursor.execute("INSERT INTO Accounts (Email, PasswordHash, Role) VALUES (%s, %s, 'Student')",
                           (email, hasher.hash(password)))
            account_id = cursor.lastrowid
            cursor.execute("INSERT INTO Students (AccountID, FullName, Major) VALUES (%s, %s, %s)",
                           (account_id, full_name.strip(), major.strip()))
        conn.commit()
        return True, f"Added student {full_name.strip()}."
    except IntegrityError as err:
        conn.rollback()
        return False, "An account with that email already exists." if err.errno == 1062 else _integrity_message(err)
    except Error as err:
        conn.rollback()
        return False, _error_message(err)
    finally:
        conn.close()

def remove_student(email):
    """Delete the student row and the login account together (one transaction)."""
    email = email.strip().lower()
    conn = create_connection()
    try:
        conn.start_transaction()
        with conn.cursor() as cursor:
            
            cursor.execute("SELECT AccountID FROM Accounts WHERE Email = %s AND Role = 'Student'",
                           (email,))
            row = cursor.fetchone()
            if row is None:
                conn.rollback()
                return False, "No student account found with that email."
            account_id = row[0]

            cursor.execute("DELETE FROM Students WHERE AccountID = %s", (account_id,))
            cursor.execute("DELETE FROM Accounts WHERE AccountID = %s", (account_id,))
        conn.commit()
        return True, f"Removed student {email}."
    except IntegrityError as err:
        conn.rollback()
        if err.errno == 1451:  
            return False, "Cannot remove this student because they have related records (e.g. enrollments)."
        return False, _integrity_message(err)
    except Error as err:
        conn.rollback()
        return False, _error_message(err)
    finally:
        conn.close()
# ---------- sections ----------

def list_sections(term=None, year=None):
    query = """
        SELECT s.SectionID, c.CourseCode, c.CourseTitle, p.FullName AS Professor,
               s.Term, s.Year, s.Day, s.StartTime, s.EndTime, s.Capacity,
               COUNT(e.EnrollmentID) AS Enrolled
        FROM Sections s
        JOIN Courses c ON c.CourseID = s.CourseID
        JOIN Professors p ON p.ProfessorID = s.ProfessorID
        LEFT JOIN Enrollments e ON e.SectionID = s.SectionID AND e.Status = 'ENROLLED'
        WHERE (%s IS NULL OR s.Term = %s) AND (%s IS NULL OR s.Year = %s)
        GROUP BY s.SectionID, c.CourseCode, c.CourseTitle, p.FullName, s.Term, s.Year,
                 s.Day, s.StartTime, s.EndTime, s.Capacity
        ORDER BY s.Year DESC, s.Term, c.CourseCode, s.SectionID
    """
    return _select(query, (term, term, year, year))


def add_section(course_id, professor_id, term, year, capacity, day, start_time, end_time):
    return _write("""
        INSERT INTO Sections (CourseID, ProfessorID, Term, Year, Capacity, Day, StartTime, EndTime)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, (course_id, professor_id, term, year, capacity, day, start_time, end_time), "Section created.")


def edit_section(section_id, professor_id, capacity, day, start_time, end_time):
    """Update a section. Capacity can't drop below the number already enrolled."""
    conn = create_connection()
    try:
        conn.start_transaction()
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM Enrollments WHERE SectionID = %s AND Status = 'ENROLLED'",
                           (section_id,))
            enrolled = cursor.fetchone()[0]
            if capacity < enrolled:
                conn.rollback()
                return False, f"Capacity can't be below the {enrolled} students already enrolled."
            cursor.execute("""
                UPDATE Sections SET ProfessorID = %s, Capacity = %s, Day = %s, StartTime = %s, EndTime = %s
                WHERE SectionID = %s
            """, (professor_id, capacity, day, start_time, end_time, section_id))
        conn.commit()
        return True, "Section updated."
    except IntegrityError as err:
        conn.rollback()
        return False, _integrity_message(err)
    except Error as err:
        conn.rollback()
        return False, _error_message(err)
    finally:
        conn.close()


def delete_section(section_id):
    """Permanent DELETE; blocked by the foreign key if any enrollment references it."""
    return _write("DELETE FROM Sections WHERE SectionID = %s", (section_id,), "Section deleted.",
                  "That section no longer exists.")


# ---------- enrollments ----------

def all_enrollments(status=None, term=None, year=None):
    query = """
        SELECT e.EnrollmentID, st.StudentID, st.FullName AS Student, s.SectionID,
               c.CourseCode, s.Term, s.Year, e.Status, e.Grade
        FROM Enrollments e
        JOIN Students st ON st.StudentID = e.StudentID
        JOIN Sections s ON s.SectionID = e.SectionID
        JOIN Courses c ON c.CourseID = s.CourseID
        WHERE (%s IS NULL OR e.Status = %s)
          AND (%s IS NULL OR s.Term = %s) AND (%s IS NULL OR s.Year = %s)
        ORDER BY s.Year DESC, s.Term, c.CourseCode, st.FullName
    """
    return _select(query, (status, status, term, term, year, year))


def force_enroll(student_id, section_id):
    """Admin override: enroll regardless of capacity. Re-activates a DROPPED row if one exists."""
    conn = create_connection()
    try:
        conn.start_transaction()
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute("SELECT EnrollmentID, Status FROM Enrollments WHERE StudentID = %s AND SectionID = %s FOR UPDATE",
                           (student_id, section_id))
            existing = cursor.fetchone()
            if existing and existing["Status"] != "DROPPED":
                conn.rollback()
                return False, f"Student already has a {existing['Status']} record for this section."
            if existing:
                cursor.execute("UPDATE Enrollments SET Status = 'ENROLLED', Grade = 'N/A' WHERE EnrollmentID = %s",
                               (existing["EnrollmentID"],))
            else:
                cursor.execute("INSERT INTO Enrollments (StudentID, SectionID, Status, Grade) VALUES (%s, %s, 'ENROLLED', 'N/A')",
                               (student_id, section_id))
        conn.commit()
        return True, "Student enrolled (capacity override)."
    except IntegrityError as err:
        conn.rollback()
        return False, _integrity_message(err)
    except Error as err:
        conn.rollback()
        return False, _error_message(err)
    finally:
        conn.close()


def force_drop(student_id, section_id):
    return _write("UPDATE Enrollments SET Status = 'DROPPED' WHERE StudentID = %s AND SectionID = %s AND Status = 'ENROLLED'",
                  (student_id, section_id), "Student dropped.", "That student isn't enrolled in that section.")


def set_grade(enrollment_id, grade):
    """Post a final grade: marks the enrollment COMPLETED."""
    if grade not in VALID_GRADES:
        return False, "Not a valid grade."
    return _write("UPDATE Enrollments SET Status = 'COMPLETED', Grade = %s WHERE EnrollmentID = %s AND Status <> 'DROPPED'",
                  (grade, enrollment_id), "Grade posted.", "Can't grade a dropped or missing enrollment.")
