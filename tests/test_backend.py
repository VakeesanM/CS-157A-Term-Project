"""Backend checks against the sample data.

Run from the project root right after a fresh setup (it changes data):
    python sql-set-up/set_up.py
    python -m unittest tests/test_backend.py -v
"""
import os
import sys
import threading
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from backend import admin, student  # noqa: E402
from backend.sign_in import sign_in  # noqa: E402


class LoginTests(unittest.TestCase):
    def test_valid_login_returns_account_id_and_role(self):
        result = sign_in("emma.johnson@school.edu", "Maple#2041")
        self.assertEqual(result[1], "Student")

    def test_wrong_password_is_rejected(self):
        self.assertIsNone(sign_in("emma.johnson@school.edu", "nope"))

    def test_admin_login(self):
        self.assertEqual(sign_in("esha.hooda@school.edu", "EHpass")[1], "Admin")


class SearchTests(unittest.TestCase):
    def test_search_by_code(self):
        results = student.search("157A")
        self.assertTrue(any(r["CourseCode"] == "CS 157A" for r in results))

    def test_search_by_professor(self):
        results = student.search(professor="Ivanov")
        self.assertTrue(all("Ivanov" in r["Professor"] for r in results))

    def test_full_section_shows_zero_seats(self):
        self.assertEqual(student.search("CS 156")[0]["SeatsLeft"], 0)


class EnrollmentTests(unittest.TestCase):
    """Student 4 = Noah, enrolled in section 7 (CS 147 TR 9:00).

    Tests 01-05 are rejections (no state change); 06+ form an ordered chain.
    """
    student.enroll(4, 14)[0]
    def test_can_enroll_false_when_full(self):
        self.assertIs(student.can_enroll(12), False)

    def test_fll_section_rejected(self):
        self.assertEqual(student.enroll(10, 12), (False, "This section is full."))

    def test_past_term_rejected(self):
        self.assertIs(student.enroll(4, 1)[0], False)

    def test_duplicate_rejected(self):
        self.assertIs(student.enroll(1, 10)[0], False)
    def test_second_section_of_same_course_rejected(self):
        self.assertIs(student.enroll(1, 11)[0], False)

    def test_time_conflict_rejected(self):
        self.assertIn("conflict", student.enroll(4, 18)[1])
    def test_valid_enroll(self):
        student.drop(4, 14)
        self.assertEqual(student.enroll(4, 14), (True, "Enrolled successfully."))

    def test_drop_sets_dropped(self):
        test = student.drop(4, 14)
        print(test)
        self.assertIs(test[0], True)

    def test_history_keeps_the_record(self):
        dropped = admin.all_enrollments(status="DROPPED")
        print(dropped)
        self.assertTrue(any(r["SectionID"] == 14 for r in dropped if "SectionID" in r))

    def test_re_enroll_after_drop(self):
        self.assertIs(student.enroll(4, 14)[0], True)




class AdminTests(unittest.TestCase):

    def test_add_course(self):
        
        self.assertTrue(admin.add_course("CS 166", "Information Security", 3))

    def test_duplicate_course_code_rejected(self):
        admin.add_course("CS 166", "Information Security", 3)
        test = admin.add_course("CS 166", "Information Security", 3)
#        print(test)
        self.assertIs(test[0], False)

    def test_check_rejects_zero_units(self):
        self.assertIs(admin.add_course("CS 998", "Bad", 0)[0], False)

    def test__delete_referenced_course_blocked(self):
        self.assertIs(admin.delete_course(1)[0], False)

    def test_delete_unreferenced_course(self):
        new_id = next(
            c["CourseID"] for c in admin.list_courses() if c["CourseCode"] == "CS 166" )
        self.assertTrue(admin.delete_course(new_id)[0])

    def test_add_student_creates_account_and_student(self):
        
        admin.remove_student('zoe.park@school.edu')
        test = admin.add_student("zoe.park@school.edu", "Secret99", "Zoe Park", "CS")[0]
        self.assertTrue(test)

    def test_new_student_can_log_in(self):
        self.assertEqual(sign_in("zoe.park@school.edu", "Secret99")[1], "Student")
    def test_capacity_cannot_go_below_enrolled(self):
        self.assertIs(
            admin.edit_section(10, 7, 1, "MW", "13:30", "14:45")[0], False
        )

    def test_force_enroll_ignores_capacity(self):
        admin.force_drop(5,12)
        test = admin.force_enroll(5, 12)
        print(test)
        self.assertTrue(test[0])

    def test_student_info_hides_password_hash(self):
        self.assertNotIn("PasswordHash", admin.get_student_info(1))


if __name__ == "__main__":
    unittest.main()