"""Streamlit entry point (presentation tier): login page, then the student or admin dashboard.

Run from the project root:  streamlit run src/main.py
"""
import time

import streamlit as st
from mysql.connector import Error

from backend.connection import DatabaseConnectionError, check_connection
from backend.sign_in import sign_in
from ui.admin_view import render_admin
from ui.student_view import render_student

st.set_page_config(page_title="College Class Registration Portal", page_icon="🖥️", layout="wide")
st.title("College Class Registration Portal")

# Stop early with a clear message if MySQL is down or .env is wrong, instead of crashing.
if problem := check_connection():
    st.error(problem)
    st.stop()

if 'session' not in st.session_state:
    st.session_state.session = 1 # This is just a placeholder
    st.session_state.AccountID = None
    st.session_state.StudentID = None
    st.session_state.rights = None

try:
    if not st.session_state.AccountID:

        st.header("Login In")

        email = st.text_input("Enter your school email address", placeholder="first.last@school.edu")
        password = st.text_input("Enter your password", type="password")

        if st.button("Login In"):
            if info := sign_in(email, password):
                st.session_state.AccountID = info[0]
                st.session_state.rights = info[1]
                st.write("Login Succesful")
                time.sleep(1)
                st.rerun()
            else:
                st.error("Invalid Email or Password!")

    # Role-based access: the Role column decides which dashboard is shown.
    if st.session_state.AccountID and st.session_state.rights == "Student":
        render_student(st.session_state.AccountID)

    if st.session_state.AccountID and st.session_state.rights == "Admin":
        render_admin()

except DatabaseConnectionError as err:
    st.error(str(err))
except Error as err:  # any other MySQL error that wasn't handled in the backend
    st.error(f"Database error: {err.msg}")


if st.session_state.AccountID:
    if st.button("Log Out!"):
        st.session_state.AccountID = None
        st.session_state.StudentID = None
        st.session_state.rights = None
        st.rerun()
