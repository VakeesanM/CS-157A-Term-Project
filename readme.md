# Overview

This is term project for SJSU's CS 157A(Intro to Database Management Courses) done by Esha Hooda & Vakeesan Moorthy.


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
- **Application logic:** Python functions (`src/backend/student.py`, `src/backend/admin.py`, `src/backend/sign_in.py`)
- **Data:** MySQL, accessed with `mysql-connector-python` and parameterized SQL (no ORM)

The current registration term is set in `src/backend/settings.py` (Spring 2027).
The ER diagram, schema, functional dependencies and BCNF check are in `docs/schema_and_bcnf.md` (diagram: `docs/er_diagram.png`).

## How to Run

```bash
pip install -r requirements.txt
cp .envcopy .env
# Fill out the .env file
del .envcopy
python sql-set-up/set_up.py
streamlit run src/main.py
```
On Mac/Linux use `rm .envcopy` instead of `del .envcopy`. Re-running `set_up.py` rebuilds the database from scratch.

## Tests
Run these right after a fresh `set_up.py`, because the tests change data:
```bash
python tests/test_backend.py
```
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

