"""Student Registry: Streamlit frontend for the FastAPI backend.

Run from this folder:  streamlit run app.py
"""
import time
from datetime import datetime
from html import escape
from urllib.parse import quote

import requests
import streamlit as st

GRADES = {
    "A+": "#8fd3bf",
    "A": "#5fa892",
    "B+": "#a8bd87",
    "B": "#c5cc8a",
    "C": "#e3a45f",
    "F": "#ee7b72",
}

st.set_page_config(page_title="Student Registry", page_icon="🎓", layout="wide")
st.html("""<style>
@import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&display=swap');
.block-container {max-width: 1150px; padding-top: 4.5rem;}
.title {font: 3rem/1.1 'Instrument Serif', serif;} .title i {color:#8fd3bf;}
.muted {color:#96958f; font-size:.8rem;}
.card {background:#1b1b1b; border:1px solid #2c2c2c; border-radius:12px; padding:14px 16px; min-height:125px;}
.label {color:#96958f; font-size:.68rem; letter-spacing:.08em; text-transform:uppercase;}
.big {font: 2.5rem/1.25 'Instrument Serif', serif;}
.spread {display:flex; gap:3px; margin:18px 0 12px;} .spread div {height:8px; border-radius:2px;}
.ring {width:82px; height:82px; border-radius:50%; display:grid; place-items:center; flex-shrink:0;}
.ring span {width:68px; height:68px; border-radius:50%; background:#222; display:grid; place-items:center;
            font: 1.8rem 'Instrument Serif', serif;}
.row {display:flex; gap:14px; align-items:center;} .field {display:flex; gap:12px; margin:8px 0; font-size:.9rem;}
.field b {width:60px; color:#96958f; font-weight:400;} .field span {overflow-wrap:anywhere;}
</style>""")

state = st.session_state
state.setdefault("log", [])
state.setdefault("selected", None)
state.setdefault("page", 1)


# ---------- API ----------
def api(method, path, **kwargs):
    """Call the backend. Returns (data, error, call_info) and records the call."""
    base = state.get("base_url", "http://127.0.0.1:8000").rstrip("/")
    started = time.perf_counter()
    status, data, error = "ERR", None, None
    try:
        response = requests.request(method, base + path, timeout=5, **kwargs)
        status = response.status_code
        body = response.json()
        if response.ok:
            data = body
        else:
            detail = body.get("detail", f"HTTP {status}")
            error = ("\n\n".join(f"**{e['loc'][-1]}**: {e['msg']}" for e in detail)
                     if isinstance(detail, list) else str(detail))
    except requests.ConnectionError:
        error = f"Cannot reach the backend at {base}. Is uvicorn running?"
    except (requests.RequestException, ValueError):
        error = f"Request failed (status {status}). Check the backend terminal."
    info = {"time": datetime.now().strftime("%H:%M:%S"), "method": method, "path": path,
            "status": status, "ms": round((time.perf_counter() - started) * 1000)}
    state.log = [info, *state.log][:30]
    return data, error, info


def to_rows(records):
    return [{"id": student_id, **info} for student_id, info in records.items()]


def done(message):
    state.flash = message
    st.rerun()


# ---------- Dialogs ----------
@st.dialog("Student details")
def student_dialog(student=None):
    old = student or {}
    with st.form("student_form", border=False):
        student_id = st.text_input("Student ID", old.get("id", ""), disabled=bool(student)).strip()
        name = st.text_input("Name", old.get("name", ""), max_chars=50).strip()
        left, right = st.columns(2)
        age = left.number_input("Age", 1, 100, old.get("age"))
        marks = right.number_input("Marks", 0, 100, old.get("marks"))
        course = st.text_input("Course", old.get("course", ""), max_chars=50).strip()
        email = st.text_input("Email", old.get("email", "")).strip()
        submitted = st.form_submit_button("Save", type="primary", width="stretch")
    if not submitted:
        return
    values = {"name": name, "age": age, "course": course, "marks": marks, "email": email}
    if not student_id or any(v in ("", None) for v in values.values()):
        st.warning("Please fill in every field.")
        return
    if not student and not student_id.replace("-", "").replace("_", "").isalnum():
        st.warning("Student ID may contain only letters, numbers, '-' and '_'.")
        return
    if student:  # send only what changed
        changes = {k: v for k, v in values.items() if v != old[k]}
        _, error, _ = api("PUT", f"/update/{quote(student_id, safe='')}", json=changes)
    else:
        _, error, _ = api("POST", "/create", json={"id": student_id, **values})
    if error:
        st.error(error)
    else:
        state.selected = student_id
        done(f"Student {student_id} saved.")


@st.dialog("Delete student?")
def delete_dialog(student):
    st.text(f"{student['name']} ({student['id']}) will be removed. This cannot be undone.")
    if st.button("Delete", type="primary", width="stretch"):
        _, error, _ = api("DELETE", f"/delete/{quote(student['id'], safe='')}")
        if error:
            st.error(error)
        else:
            state.selected = None
            done(f"Student {student['id']} deleted.")


# ---------- Sidebar ----------
with st.sidebar:
    st.caption("CONNECTION")
    st.text_input("API base URL", "http://127.0.0.1:8000", key="base_url")
    records, error, _ = api("GET", "/stud")
    if error:
        st.error("Disconnected")
    else:
        st.success(f"Connected · {len(records)} students")
    st.button("↻ Refresh", width="stretch")

    st.caption("QUICK FIND")
    with st.form("find", border=False):
        wanted = st.text_input("Student ID", placeholder="S001").strip()
        if st.form_submit_button("Open profile", width="stretch") and wanted:
            if "/" in wanted or wanted in (".", ".."):
                st.error("That is not a valid Student ID.")
            else:
                _, find_error, _ = api("GET", f"/stud/{quote(wanted, safe='')}")
                if find_error:
                    st.error(find_error)
                else:
                    state.selected = wanted
    with st.expander("Endpoints used"):
        st.code("GET /stud\nGET /stud/{id}\nGET /filter\nGET /sort\nGET /paginate\n"
                "POST /create\nPUT /update/{id}\nDELETE /delete/{id}", language=None)

# ---------- Header and stats ----------
head, action = st.columns([5, 1], vertical_alignment="bottom")
head.html('<div class="title">Student <i>Registry</i></div>'
          '<div class="muted">A front desk for your FastAPI student records.</div>')
if action.button("＋ New student", width="stretch", disabled=bool(error)):
    student_dialog()
if "flash" in state:
    st.toast(state.pop("flash"))
if error:
    st.error(error)
    st.stop()

students = to_rows(records)
total = len(students)
average = sum(s["marks"] for s in students) / total if total else 0
courses = sorted({s["course"] for s in students})
top = max(students, key=lambda s: s["marks"], default=None)
counts = {g: sum(s["grade"] == g for s in students) for g in GRADES}


def card(column, label, body):
    column.html(f'<div class="card"><div class="label">{label}</div>{body}</div>')


c1, c2, c3, c4 = st.columns(4)
card(c1, "Students", f'<div class="big">{total}</div><div class="muted">across {len(courses)} courses · '
     f'avg age {sum(s["age"] for s in students) / total if total else 0:.1f}</div>')
card(c2, "Class average", f'<div class="big">{average:.1f}</div><div class="muted">'
     f'{total - counts["F"]} of {total} passing (60+)</div>')
card(c3, "Top scorer", f'<div class="big">{top["marks"] if top else "–"}</div><div class="muted">'
     f'{escape(top["name"] + " · " + top["course"]) if top else "No students yet"}</div>')
card(c4, "Grade spread", '<div class="spread">' + "".join(
    f'<div style="flex:{n};background:{GRADES[g]}"></div>' for g, n in counts.items() if n)
    + '</div><div class="muted">' + " ".join(
    f'<span style="color:{GRADES[g]}">■</span> {g} {n}' for g, n in counts.items()) + "</div>")

roster, insights, activity = st.tabs(["Roster", "Insights", "Activity"])

# ---------- Roster ----------
with roster:
    search_col, size_col = st.columns([3, 1])
    query = search_col.text_input("Search", placeholder="🔍 Search by name, email or ID…",
                                  label_visibility="collapsed").strip().lower()
    limit = size_col.selectbox("Per page", [5, 10, 20, 50], index=1,
                               format_func=lambda n: f"{n} per page", label_visibility="collapsed")
    course = st.pills("Course", courses, label_visibility="collapsed")
    a, b, c = st.columns([2, 1.2, 2])
    sort_by = a.pills("Sort by", ["marks", "name", "age"], format_func=str.title)
    order = b.segmented_control("Order", ["asc", "desc"], default="asc", disabled=not sort_by,
                                format_func={"asc": "↑ Asc", "desc": "↓ Desc"}.get) or "asc"
    low, high = c.slider("Marks range", 0, 100, (0, 100))

    filters = (query, limit, course, sort_by, order, low, high)
    if state.get("filters") != filters:  # any filter change goes back to page 1
        state.filters, state.page = filters, 1

    # The backend cannot combine filters, so pick one endpoint and narrow the rest here.
    narrowed = bool(query or course or sort_by) or (low, high) != (0, 100)
    if not narrowed:
        pages = max(1, -(-total // limit))
        state.page = min(state.page, pages)
        data, error, call = api("GET", f"/paginate?page={state.page}&limit={limit}")
        rows, found = (data["students"], total) if data else ([], 0)
    else:
        if sort_by:
            data, error, call = api("GET", f"/sort?sort_by={sort_by}&order={order}")
            matches = data or []
        elif course:
            data, error, call = api("GET", f"/filter?course={quote(course, safe='')}")
            matches = to_rows(data or {})
        else:
            data, error, call = api("GET", "/stud")
            matches = to_rows(data or {})
        matches = [s for s in matches
                   if (not course or s["course"].lower() == course.lower())
                   and low <= s["marks"] <= high
                   and query in f"{s['id']} {s['name']} {s['email']}".lower()]
        found = len(matches)
        pages = max(1, -(-found // limit))
        state.page = min(state.page, pages)
        rows = matches[(state.page - 1) * limit : state.page * limit]

    st.code(f"{call['method']} {call['path']}    →  {call['status']} · {call['ms']} ms", language=None)
    if error:
        st.error(error)

    table_col, profile_col = st.columns([2.4, 1])
    with table_col:
        if rows:
            ids = [s["id"] for s in rows]
            key = "table_" + "_".join(ids)

            def pick(key=key, ids=ids):
                chosen = state[key].selection.rows
                state.selected = ids[chosen[0]] if chosen else None

            st.dataframe(
                rows, key=key, on_select=pick, selection_mode="single-row", hide_index=True,
                width="stretch", column_order=["id", "name", "course", "age", "marks", "grade"],
                column_config={
                    "id": "ID", "name": "Name", "course": "Course", "age": "Age", "grade": "Grade",
                    "marks": st.column_config.ProgressColumn("Marks", min_value=0, max_value=100,
                                                             format="%d"),
                },
            )
            st.caption("Tick a row to open the student's profile.")
        else:
            st.info("No students match." if total else "The database is empty.")

        prev, info, nxt = st.columns([1, 2, 1])

        def turn(step):
            state.page += step

        prev.button("← Prev", disabled=state.page <= 1, on_click=turn, args=(-1,), width="stretch")
        info.caption(f"{found} students · page {state.page} of {pages}")
        nxt.button("Next →", disabled=state.page >= pages, on_click=turn, args=(1,), width="stretch")

    with profile_col:
        student = next((s for s in students if s["id"] == state.selected), None)
        if not student:
            st.info("No profile open.")
        else:
            peers = [s for s in students if s["course"].lower() == student["course"].lower()]
            rank = 1 + sum(s["marks"] > student["marks"] for s in students)
            course_rank = 1 + sum(s["marks"] > student["marks"] for s in peers)
            colour = GRADES[student["grade"]]
            st.html(f"""<div class="card">
              <div class="label">{escape(student['id'])}</div>
              <div class="big">{escape(student['name'])}</div>
              <div class="row"><div class="ring" style="background:conic-gradient({colour}
                   {student['marks']}%, #333 0)"><span>{student['marks']}</span></div>
                <div class="muted"><b style="color:{colour}">{student['grade']}</b><br>
                  #{rank} of {total} overall<br>#{course_rank} of {len(peers)} in course</div></div>
              <div class="field"><b>Course</b><span>{escape(student['course'])}</span></div>
              <div class="field"><b>Age</b><span>{student['age']}</span></div>
              <div class="field"><b>Email</b><span>{escape(student['email'])}</span></div>
              <div class="muted">vs class average ({average:.1f}): {student['marks'] - average:+.1f}</div>
            </div>""")
            left, right = st.columns(2)
            if left.button("Edit", width="stretch"):
                student_dialog(student)
            if right.button("Delete", width="stretch"):
                delete_dialog(student)

# ---------- Insights ----------
with insights:
    if not students:
        st.info("Add students to see insights.")
    else:
        by_course = [[s for s in students if s["course"] == name] for name in courses]
        summary = [{"Course": name, "Students": len(group),
                    "Average marks": round(sum(s["marks"] for s in group) / len(group), 1)}
                   for name, group in zip(courses, by_course)]
        left, right = st.columns(2)
        left.caption("AVERAGE MARKS BY COURSE")
        left.bar_chart(summary, x="Course", y="Average marks", color="#ff4b5c")
        right.caption("STUDENTS PER COURSE")
        right.bar_chart(summary, x="Course", y="Students", color="#8fd3bf")

# ---------- Activity ----------
with activity:
    st.caption("API CALLS IN THIS SESSION, NEWEST FIRST")
    st.dataframe(state.log, hide_index=True, width="stretch")