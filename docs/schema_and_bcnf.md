# Schema and BCNF Check

![ER diagram](er_diagram.png)

Six tables, all in BCNF: in every table, the left side of every nontrivial functional dependency is a superkey (a candidate key or a superset of one).

| Table | Candidate keys | Functional dependencies | BCNF? |
|---|---|---|---|
| Accounts(AccountID, Email, PasswordHash, Role) | AccountID; Email (UNIQUE) | AccountID → Email, PasswordHash, Role; Email → AccountID, PasswordHash, Role | Yes: both left sides are keys |
| Students(StudentID, AccountID, FullName, Major) | StudentID; AccountID (UNIQUE) | StudentID → AccountID, FullName, Major; AccountID → StudentID, FullName, Major | Yes |
| Professors(ProfessorID, FullName, Department, Email) | ProfessorID; Email (UNIQUE) | ProfessorID → FullName, Department, Email; Email → ProfessorID, FullName, Department | Yes |
| Courses(CourseID, CourseCode, CourseTitle, Units) | CourseID; CourseCode (UNIQUE) | CourseID → CourseCode, CourseTitle, Units; CourseCode → CourseID, CourseTitle, Units | Yes |
| Sections(SectionID, CourseID, ProfessorID, Term, Year, Capacity, Day, StartTime, EndTime) | SectionID | SectionID → all other attributes | Yes: CourseID doesn't determine the professor or time, and ProfessorID doesn't determine the course, so there's no non-key determinant |
| Enrollments(EnrollmentID, StudentID, SectionID, Status, Grade) | EnrollmentID; (StudentID, SectionID) (UNIQUE) | EnrollmentID → StudentID, SectionID, Status, Grade; StudentID, SectionID → EnrollmentID, Status, Grade | Yes: Status and Grade depend on the whole (StudentID, SectionID) pair, not on either part alone |

## Why this design avoids anomalies
- Course details (title, units) live only in Courses, not on every section or enrollment, so there's no update anomaly when a title changes.
- Professor details live only in Professors.
- Dropping a class sets Status = 'DROPPED' instead of deleting the row, so history isn't lost (no deletion anomaly).
- Login data (Email, PasswordHash) is separated from student profile data, and the hash is never returned to the UI.

## Relationships (ER → relations)
- Accounts 1 — 1 Students: AccountID is a UNIQUE foreign key in Students.
- Courses 1 — N Sections: CourseID foreign key in Sections.
- Professors 1 — N Sections: ProfessorID foreign key in Sections.
- Students M — N Sections through Enrollments, which carries the relationship attributes Status and Grade.

## Integrity rules enforced by the database
- PRIMARY KEY and UNIQUE on Email, CourseCode, AccountID and (StudentID, SectionID), which rejects duplicate enrollment.
- FOREIGN KEYs on every reference. Deleting a course that has sections (or a section that has enrollments) is rejected.
- CHECK: Role in (Student, Admin); Status in (ENROLLED, DROPPED, COMPLETED); Units > 0; Capacity > 0; EndTime > StartTime.
- NOT NULL on every column. Pending grades use 'N/A'.
- Capacity: `enroll()` runs in a transaction with `SELECT ... FOR UPDATE` on the section row, so two students can't both take the last seat (tested in `tests/test_backend.py`).
