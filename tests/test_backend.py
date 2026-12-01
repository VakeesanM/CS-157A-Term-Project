"""Backend checks against the sample data.

Run from the project root right after a fresh setup (it changes data):
    python sql-set-up/set_up.py
    python tests/test_backend.py
"""
import os
import sys
import threading

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from backend import admin, student  # noqa: E402
from backend.sign_in import sign_in  # noqa: E402

passed = 0


def check(name, condition):
    global passed
    if not condition:
        raise AssertionError(f"FAILED: {name}")
    passed += 1
    print(f"ok  {name}")


# login
check("valid login returns [AccountID, Role]", sign_in("emma.johnson@school.edu", "Maple#2041")[1] == "Student")
check("wrong password is rejected", sign_in("emma.johnson@school.edu", "nope") is None)
check("admin login", sign_in("esha.hooda@school.edu", "EHpass")[1] == "Admin")

# search
check("search by code", any(r["CourseCode"] == "CS 157A" for r in student.search("157A")))
check("search by professor", all("Ivanov" in r["Professor"] for r in student.search(professor="Ivanov")))
check("full section shows 0 seats", [r for r in student.search("CS 156")][0]["SeatsLeft"] == 0)

# enrollment rules (student 4 = Noah, enrolled in section 7, CS 147 TR 9:00)
check("can_enroll false when full", student.can_enroll(12) is False)
check("full section rejected", student.enroll(4, 12) == (False, "This section is full."))
check("past term rejected", student.enroll(4, 1)[0] is False)
check("duplicate rejected", student.enroll(1, 10)[0] is False)
check("second section of same course rejected", student.enroll(1, 11)[0] is False)
check("time conflict rejected", "conflict" in student.enroll(4, 18)[1])
check("valid enroll", student.enroll(4, 14) == (True, "Enrolled successfully."))
check("drop sets DROPPED", student.drop(4, 14)[0] is True)
check("history keeps the record", any(r["SectionID"] == 14 for r in admin.all_enrollments(status="DROPPED") if "SectionID" in r))
check("re-enroll after drop", student.enroll(4, 14)[0] is True)

# concurrency: 1 seat left, 4 students race for it
admin.edit_section(15, 13, 2, "MW", "12:00", "13:15")  # section 15 has 1 enrolled -> 1 seat left
results = {}
threads = [threading.Thread(target=lambda s=s: results.update({s: student.enroll(s, 15)})) for s in (5, 7, 8, 9)]
[t.start() for t in threads]
[t.join() for t in threads]
check("only one student gets the last seat", sum(ok for ok, _ in results.values()) == 1)

# admin CRUD
check("add course", admin.add_course("CS 166", "Information Security", 3)[0])
check("duplicate course code rejected", admin.add_course("CS 166", "Dup", 3)[0] is False)
check("CHECK rejects 0 units", admin.add_course("CS 998", "Bad", 0)[0] is False)
new_id = [c for c in admin.list_courses() if c["CourseCode"] == "CS 166"][0]["CourseID"]
check("delete referenced course blocked", admin.delete_course(1)[0] is False)
check("delete unreferenced course", admin.delete_course(new_id)[0])
check("add student creates account + student", admin.add_student("zoe.park@school.edu", "Secret99", "Zoe Park", "CS")[0])
check("new student can log in", sign_in("zoe.park@school.edu", "Secret99")[1] == "Student")
check("capacity can't go below enrolled", admin.edit_section(10, 7, 1, "MW", "13:30", "14:45")[0] is False)
check("force enroll ignores capacity", admin.force_enroll(4, 12)[0])
check("student info hides password hash", "PasswordHash" not in admin.get_student_info(1))

print(f"\nAll {passed} checks passed.")
