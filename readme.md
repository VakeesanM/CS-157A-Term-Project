# Spartan Course Management and Registration

SJSU CS 157A (Introduction to Database Management Systems) term project by Esha Hooda and Vakeesan Moorthy.

Link to Live Website: [Click Here](https://student-latest-g1x8.onrender.com/)

## Project Overview

A three-tier web app for course registration. Students log in to search sections, register, drop classes, and view their schedule and academic history. Admins manage courses, sections, professors, students and enrollments. The MySQL database enforces the rules itself: no duplicate enrollments, no overbooked sections, and six tables normalized to BCNF.

## Features

**Students:** log in, search sections by course code/title, professor and days (with live seats left), register, drop current-term classes, view the current schedule, and view academic history with GPA.

**Admins:** add, edit and delete courses (delete only when unreferenced); create, edit and delete sections; add professors; add students (creates the login account and student record in one transaction); view all enrollments; force-enroll or drop students regardless of capacity; post final grades.

**Registration rules:**
- Duplicate enrollment is rejected by `UNIQUE(StudentID, SectionID)`.
- Full sections are rejected by a transaction-based capacity check (`SELECT ... FOR UPDATE`).
- Students can't take two sections of the same course or two classes at overlapping times.
- Dropping sets Status to `DROPPED` instead of deleting the row.

## Architecture (3-tier)
- **Presentation:** Streamlit (`src/main.py`, `src/ui/`)
- **Application logic:** Python functions (`src/backend/sign_in.py`, `src/backend/student.py`, `src/backend/admin.py`)
- **Data:** MySQL, accessed with `mysql-connector-python` and parameterized SQL (no ORM). The connection is opened in `src/backend/connection.py`.

The ER diagram, schema, functional dependencies and BCNF check are in `docs/schema_and_bcnf.md` (diagram: `docs/er_diagram.png`). The current registration term is set in `src/backend/settings.py` (Spring 2027).

## Project Structure

```
CS-157A-Term-Project/
├── readme.md
├── requirements.txt          Python dependencies
├── .envcopy                  template for your .env (database login)
├── sql-set-up/
│   ├── create_schema.sql     creates the database, 6 tables and all constraints
│   ├── initialize_data.sql   sample data: 15+ rows per table, no NULLs
│   └── set_up.py             runs both scripts in order
├── src/
│   ├── main.py               Streamlit entry point: login, then the right dashboard
│   ├── backend/              application logic and SQL
│   │   ├── connection.py     MySQL connection and connection-error handling
│   │   ├── sign_in.py        login with argon2 password hashes
│   │   ├── student.py        search, enroll, drop, schedule, history, GPA
│   │   ├── admin.py          course/section/professor/student CRUD, overrides, grades
│   │   └── settings.py       current registration term
│   └── ui/                   Streamlit pages (student_view.py, admin_view.py, common.py)
├── tests/test_backend.py     27 automated backend checks
└── docs/                     ER diagram and BCNF write-up
```

## Requirements

- Python 3.11 or newer
- MySQL Server 8.0 or newer, running locally (or reachable over the network)
- The Python packages in `requirements.txt` (Streamlit, mysql-connector-python, argon2-cffi, python-dotenv, and their dependencies)

## Setup and Run

Run every command from the project root folder (`CS-157A-Term-Project/`). The scripts use paths relative to it, and no special file permissions are needed.

1. Install the Python packages:
   ```bash
   pip install -r requirements.txt
   ```
2. Create your database settings file:
   ```bash
   cp .envcopy .env        # Windows: copy .envcopy .env
   ```
   Then fill in `.env`:
   ```
   MYSQL_IP=localhost
   MYSQL_USER=root
   MYSQL_PASSWORD=your_mysql_password
   MYSQL_DATABASE=School
   MYSQL_PORT=3306
   ```
   Keep `MYSQL_DATABASE=School`, because that is the database `create_schema.sql` creates. `.env` is in `.gitignore`, so your password is never committed.
3. Build and fill the database:
   ```bash
   python sql-set-up/set_up.py
   ```
   It should end with `Database 'School' set up complete.` Re-running it resets all data.
4. Start the app:
   ```bash
   streamlit run src/main.py
   ```
   Your browser opens the login page (usually http://localhost:8501).

If MySQL isn't running or `.env` is wrong, `set_up.py` and the app both show a message explaining what to check instead of crashing.

## Tests
Run these right after a fresh `set_up.py`, because the tests change data:
```bash
python tests/test_backend.py
```
It should end with `All 27 checks passed.`

## Fake Accounts
If you would like to try out our applicaiton, you can login into it with anyone of these fake accounts.

**Student Accounts**
| Email | Password |
|-------|----------|
| emma.johnson@school.edu | Maple#2041 |
| liam.smith@school.edu | River$5532 |
| olivia.garcia@school.edu | Sunset!7718 |
| noah.martinez@school.edu | Falcon&3094 |
| ava.brown@school.edu | Cedar%6627 |
| ethan.davis@school.edu | Harbor@1859 |
| sophia.lopez@school.edu | Tulip*4476 |
| mason.wilson@school.edu | Granite#9203 |
| isabella.clark@school.edu | Meadow$8365 |
| lucas.young@school.edu | Comet!5981 |
| justin.young@school.edu | somethinghere |
| preston.smit@school.edu | somethingelsehereinstead |
| harper.lee@school.edu | Willow#3317 |
| jacob.nguyen@school.edu | Canyon$7740 |
| mia.patel@school.edu | Lotus!2259 |

**Admin Accounts**
| Email | Password |
|-------|----------|
| vakeesan.moorthy@school.edu | VMpass |
| esha.hooda@school.edu | EHpass |
| tahereh.arabghalizi@school.edu | TApass |

