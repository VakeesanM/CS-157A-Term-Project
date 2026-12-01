import datetime

import streamlit as st

from backend import admin as db
from backend import student as student_db
from backend.settings import CURRENT_TERM, CURRENT_YEAR
from ui.common import flash, show_flash

TERMS = ["Spring", "Summer", "Fall"]
DAYS = ["MW", "TR", "F", "MWF", "M", "T", "W", "R"]


def _result(ok_message):
    ok, message = ok_message
    flash("success" if ok else "error", message)
    st.rerun()


def render_admin():
    st.subheader("Admin Dashboard")
    show_flash()
    courses, sections, professors, students, enrollments = st.tabs(
        ["Courses", "Sections", "Professors", "Students", "Enrollments"])
    with courses:
        _courses_tab()
    with sections:
        _sections_tab()
    with professors:
        _professors_tab()
    with students:
        _students_tab()
    with enrollments:
        _enrollments_tab()


# ---------- courses ----------

def _courses_tab():
    rows = db.list_courses()
    st.dataframe(rows, hide_index=True, width="stretch")

    with st.expander("Add a course"):
        with st.form("add_course", clear_on_submit=True):
            code = st.text_input("Course code", placeholder="CS 166")
            title = st.text_input("Course title")
            units = st.number_input("Units", min_value=1, max_value=6, value=3)
            if st.form_submit_button("Add course"):
                if not code.strip() or not title.strip():
                    st.error("Code and title are required.")
                else:
                    _result(db.add_course(code, title, int(units)))

    if not rows:
        return
    label = lambda c: f"{c['CourseCode']} · {c['CourseTitle']}"

    with st.expander("Edit a course"):
        course = st.selectbox("Course to edit", rows, format_func=label, key="edit_course_pick")
        with st.form("edit_course"):
            code = st.text_input("Course code", value=course["CourseCode"])
            title = st.text_input("Course title", value=course["CourseTitle"])
            units = st.number_input("Units", min_value=1, max_value=6, value=course["Units"])
            if st.form_submit_button("Save changes"):
                _result(db.edit_course(course["CourseID"], code, title, int(units)))

    with st.expander("Delete a course"):
        st.caption("Only courses with no sections can be deleted (the foreign key blocks the rest).")
        course = st.selectbox("Course to delete", rows, format_func=label, key="delete_course_pick")
        confirm = st.checkbox("Yes, permanently delete this course", key="delete_course_confirm")
        if st.button("Delete course", disabled=not confirm):
            _result(db.delete_course(course["CourseID"]))


# ---------- sections ----------

def _sections_tab():
    col1, col2 = st.columns(2)
    term = col1.selectbox("Term", ["All"] + TERMS, index=TERMS.index(CURRENT_TERM) + 1)
    year = col2.number_input("Year (0 = all)", min_value=0, max_value=2100, value=CURRENT_YEAR)
    rows = db.list_sections(None if term == "All" else term, None if year == 0 else int(year))
    st.dataframe(rows, hide_index=True, width="stretch")

    courses, professors = db.list_courses(), db.list_professors()
    prof_label = lambda p: f"{p['FullName']} ({p['Department']})"

    with st.expander("Create a section"):
        with st.form("add_section", clear_on_submit=True):
            course = st.selectbox("Course", courses, format_func=lambda c: f"{c['CourseCode']} · {c['CourseTitle']}")
            professor = st.selectbox("Professor", professors, format_func=prof_label)
            c1, c2, c3 = st.columns(3)
            new_term = c1.selectbox("Term", TERMS, index=TERMS.index(CURRENT_TERM))
            new_year = c2.number_input("Year", min_value=2020, max_value=2100, value=CURRENT_YEAR)
            capacity = c3.number_input("Capacity", min_value=1, max_value=500, value=30)
            c4, c5, c6 = st.columns(3)
            day = c4.selectbox("Days", DAYS)
            start = c5.time_input("Start time", datetime.time(9, 0))
            end = c6.time_input("End time", datetime.time(10, 15))
            if st.form_submit_button("Create section"):
                _result(db.add_section(course["CourseID"], professor["ProfessorID"], new_term,
                                       int(new_year), int(capacity), day, start, end))

    if not rows:
        return
    sec_label = lambda s: f"#{s['SectionID']} · {s['CourseCode']} · {s['Term']} {s['Year']} · {s['Day']} {s['StartTime']}"

    with st.expander("Edit a section"):
        section = st.selectbox("Section to edit", rows, format_func=sec_label, key="edit_section_pick")
        with st.form("edit_section"):
            prof_names = [p["FullName"] for p in professors]
            professor = st.selectbox("Professor", professors, format_func=prof_label,
                                     index=prof_names.index(section["Professor"]) if section["Professor"] in prof_names else 0)
            capacity = st.number_input("Capacity", min_value=1, max_value=500, value=section["Capacity"])
            day = st.selectbox("Days", DAYS, index=DAYS.index(section["Day"]) if section["Day"] in DAYS else 0)
            start = st.time_input("Start time", datetime.datetime.strptime(section["StartTime"], "%I:%M %p").time())
            end = st.time_input("End time", datetime.datetime.strptime(section["EndTime"], "%I:%M %p").time())
            if st.form_submit_button("Save section"):
                _result(db.edit_section(section["SectionID"], professor["ProfessorID"], int(capacity), day, start, end))

    with st.expander("Delete a section"):
        st.caption("Only sections nobody has ever enrolled in can be deleted.")
        section = st.selectbox("Section to delete", rows, format_func=sec_label, key="delete_section_pick")
        confirm = st.checkbox("Yes, permanently delete this section", key="delete_section_confirm")
        if st.button("Delete section", disabled=not confirm):
            _result(db.delete_section(section["SectionID"]))


# ---------- professors ----------

def _professors_tab():
    st.dataframe(db.list_professors(), hide_index=True, width="stretch")
    with st.expander("Add a professor"):
        with st.form("add_professor", clear_on_submit=True):
            name = st.text_input("Full name")
            department = st.text_input("Department")
            email = st.text_input("Email", placeholder="first.last@school.edu")
            if st.form_submit_button("Add professor"):
                if not (name.strip() and department.strip() and email.strip()):
                    st.error("All fields are required.")
                else:
                    _result(db.add_professor(name, department, email))


# ---------- students ----------

def _students_tab():
    rows = db.list_students()
    st.dataframe(rows, hide_index=True, width="stretch")

    if rows:
        student = st.selectbox("Look up a student", rows,
                               format_func=lambda s: f"{s['FullName']} (ID {s['StudentID']})")
        info = db.get_student_info(student["StudentID"])
        st.markdown(f"**{info['FullName']}** · {info['Major']} · {info['Email']}")
        c1, c2, c3 = st.columns(3)
        c1.metric("Currently enrolled", info["CurrentlyEnrolled"])
        c2.metric("Completed", info["Completed"])
        c3.metric("Dropped", info["Dropped"])
        history = student_db.view_history(student["StudentID"])
        gpa = student_db.gpa(history)
        st.caption(f"GPA: {gpa if gpa is not None else 'N/A'}")
        current = student_db.current_classes(student["StudentID"])
        if current:
            st.write(f"{CURRENT_TERM} {CURRENT_YEAR} schedule")
            st.dataframe(current, hide_index=True, width="stretch")
        if history:
            st.write("Academic history")
            st.dataframe(history, hide_index=True, width="stretch")

    with st.expander("Add a student"):
        with st.form("add_student", clear_on_submit=True):
            name = st.text_input("Full name")
            major = st.text_input("Major")
            email = st.text_input("Email", placeholder="first.last@school.edu")
            password = st.text_input("Temporary password", type="password")
            if st.form_submit_button("Add student"):
                if not (name.strip() and major.strip() and email.strip() and password):
                    st.error("All fields are required.")
                else:
                    _result(db.add_student(email, password, name, major))


# ---------- enrollments ----------

def _enrollments_tab():
    c1, c2 = st.columns(2)
    status = c1.selectbox("Status", ["All", "ENROLLED", "COMPLETED", "DROPPED"])
    term_choice = c2.selectbox("Term", ["All terms", f"{CURRENT_TERM} {CURRENT_YEAR}"])
    term, year = (None, None) if term_choice == "All terms" else (CURRENT_TERM, CURRENT_YEAR)
    rows = db.all_enrollments(None if status == "All" else status, term, year)
    st.dataframe(rows, hide_index=True, width="stretch")

    students = db.list_students()
    current_sections = db.list_sections(CURRENT_TERM, CURRENT_YEAR)
    student_label = lambda s: f"{s['FullName']} (ID {s['StudentID']})"
    section_label = lambda s: f"#{s['SectionID']} · {s['CourseCode']} · {s['Day']} {s['StartTime']} · {s['Enrolled']}/{s['Capacity']}"

    with st.expander("Force enroll / drop (ignores capacity)"):
        student = st.selectbox("Student", students, format_func=student_label, key="force_student")
        section = st.selectbox("Section", current_sections, format_func=section_label, key="force_section")
        b1, b2 = st.columns(2)
        if b1.button("Force enroll"):
            _result(db.force_enroll(student["StudentID"], section["SectionID"]))
        if b2.button("Force drop"):
            _result(db.force_drop(student["StudentID"], section["SectionID"]))

    gradable = [r for r in rows if r["Status"] == "ENROLLED"]
    with st.expander("Post a final grade"):
        if not gradable:
            st.caption("No ENROLLED rows in the current filter.")
        else:
            enrollment = st.selectbox("Enrollment", gradable,
                                      format_func=lambda r: f"{r['Student']} · {r['CourseCode']} · {r['Term']} {r['Year']}")
            grade = st.selectbox("Grade", db.VALID_GRADES)
            if st.button("Post grade"):
                _result(db.set_grade(enrollment["EnrollmentID"], grade))
