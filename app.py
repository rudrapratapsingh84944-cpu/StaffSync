"""StaffSync: employees, attendance and leave."""
import hmac
import os
from datetime import date

import streamlit as st

import db

st.set_page_config(page_title="StaffSync", page_icon="🗂️")


def require_login():
    """Stop the page until the admin password has been entered."""
    if st.session_state.get("admin"):
        if st.sidebar.button("Log out"):
            st.session_state.clear()
            st.rerun()
        return
    st.title("StaffSync")
    expected = os.environ.get("STAFFSYNC_PASSWORD", "")
    if not expected:
        st.error("Set the STAFFSYNC_PASSWORD environment variable, then restart the app.")
        st.stop()
    with st.form("login"):
        password = st.text_input("Admin password", type="password")
        if st.form_submit_button("Log in"):
            if hmac.compare_digest(password.encode(), expected.encode()):
                st.session_state["admin"] = True
                st.rerun()
            st.error("Wrong password.")
    st.stop()


require_login()
db.init()
st.title("StaffSync")
page = st.sidebar.radio("Go to", ["Overview", "Employees", "Attendance", "Leave"])


def pick(people, label="Employee"):
    names = {p["id"]: f'{p["name"]} ({p["email"]})' for p in people}
    return st.selectbox(label, list(names), format_func=names.get)


if page == "Overview":
    today = db.attendance(date.today())
    a, b, c = st.columns(3)
    a.metric("Active employees", len(db.employees(active_only=True)))
    b.metric("Present today", sum(r["status"] == "Present" for r in today))
    c.metric("Pending leave", sum(r["status"] == "Pending" for r in db.leaves()))

elif page == "Employees":
    with st.form("add", clear_on_submit=False):
        name = st.text_input("Name")
        email = st.text_input("Email")
        department = st.text_input("Department")
        role = st.text_input("Role")
        if st.form_submit_button("Add employee"):
            try:
                db.add_employee(name, email, department, role)
                st.success("Employee added.")
            except ValueError as error:
                st.error(str(error))
    people = db.employees()
    if people:
        st.dataframe([{**p, "active": bool(p["active"])} for p in people], hide_index=True)
        chosen = pick(people, "Change status for")
        current = next(p for p in people if p["id"] == chosen)
        if st.button("Deactivate" if current["active"] else "Reactivate"):
            db.set_active(chosen, not current["active"])
            st.rerun()
    else:
        st.info("No employees yet. Add the first one above.")

elif page == "Attendance":
    people = db.employees(active_only=True)
    if not people:
        st.info("Add an employee first.")
    else:
        day = st.date_input("Date", date.today(), max_value=date.today())
        who = pick(people)
        status = st.radio("Status", ["Present", "Absent", "Half day"], horizontal=True)
        if st.button("Save attendance"):
            db.mark_attendance(who, day, status)
            st.success("Attendance saved.")
        st.dataframe(db.attendance(day), hide_index=True)

else:
    people = db.employees(active_only=True)
    if not people:
        st.info("Add an employee first.")
    else:
        with st.form("leave"):
            who = pick(people)
            start = st.date_input("From")
            end = st.date_input("To")
            reason = st.text_input("Reason")
            if st.form_submit_button("Request leave"):
                try:
                    db.request_leave(who, start, end, reason)
                    st.success("Leave requested.")
                except ValueError as error:
                    st.error(str(error))
    records = db.leaves()
    st.dataframe(records, hide_index=True)
    for r in records:
        if r["status"] == "Pending":
            st.write(f'{r["name"]}: {r["start_day"]} to {r["end_day"]}')
            yes, no = st.columns(2)
            if yes.button("Approve", key=f'a{r["id"]}'):
                db.decide_leave(r["id"], "Approved")
                st.rerun()
            if no.button("Reject", key=f'r{r["id"]}'):
                db.decide_leave(r["id"], "Rejected")
                st.rerun()
