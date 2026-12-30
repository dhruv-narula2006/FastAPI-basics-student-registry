// Student Registry: vanilla JavaScript frontend for the FastAPI backend.
const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => document.querySelectorAll(selector);
const form = $("#student-form");
const GRADES = { "A+": "#8fd3bf", A: "#5fa892", B: "#c5cc8a", C: "#e3a45f", F: "#ee7b72" };

const state = { students: [], course: "", sort: "", order: "asc", page: 1, selected: null, editing: null, log: [] };
let loadNumber = 0; // lets a newer load replace an older, slower one

/* ---------- API ---------- */
async function request(path, method = "GET", body) {
  const base = $("#base-url").value.trim().replace(/\/+$/, "");
  const call = { method, path, status: "ERR", time: new Date().toLocaleTimeString() };
  const started = performance.now();
  try {
    let response;
    try {
      response = await fetch(base + path, {
        method,
        headers: body ? { "Content-Type": "application/json" } : {},
        body: body ? JSON.stringify(body) : undefined,
      });
    } catch {
      throw new Error(`Cannot reach the backend at ${base}. Check that uvicorn is running and look at its terminal.`);
    }
    call.status = response.status;
    const data = await response.json().catch(() => null);
    if (!response.ok || data === null) {
      const detail = data?.detail;
      throw new Error(Array.isArray(detail)
        ? detail.map((e) => `${e.loc.at(-1)}: ${e.msg}`).join("\n")
        : detail || `Request failed (HTTP ${response.status}).`);
    }
    return { data, call };
  } finally {
    call.ms = Math.round(performance.now() - started);
    state.log = [call, ...state.log].slice(0, 30);
    renderActivity();
  }
}

const toRows = (records) => Object.entries(records).map(([id, info]) => ({ id, ...info }));
const studentPath = (prefix, id) => `${prefix}/${encodeURIComponent(id)}`;

/* ---------- Helpers ---------- */
// Escape stored text before putting it into HTML.
const esc = (value) => String(value).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const average = (list) => (list.length ? list.reduce((sum, s) => sum + s.marks, 0) / list.length : 0);
const courseNames = () => [...new Set(state.students.map((s) => s.course))].sort();

let toastTimer;
function toast(message) {
  $("#toast").textContent = message;
  $("#toast").className = "show";
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => ($("#toast").className = ""), 3500);
}

/* ---------- Loading ---------- */
// Full reload: all students (for cards and profile), then the roster.
async function reload() {
  try {
    const { data } = await request("/stud");
    state.students = toRows(data);
    $("#status").textContent = `Connected · ${state.students.length} students`;
    $("#status").className = "status ok";
  } catch (error) {
    state.students = [];
    $("#status").textContent = "Disconnected";
    $("#status").className = "status";
    toast(error.message);
  }
  if (!courseNames().includes(state.course)) state.course = "";
  renderCards();
  renderChips();
  renderInsights();
  renderProfile();
  await loadRoster();
}

// The backend cannot combine filters, so pick one endpoint and narrow the rest here.
async function loadRoster() {
  const mine = ++loadNumber;
  const query = $("#search").value.trim().toLowerCase();
  const limit = Number($("#limit").value);
  const low = Number($("#min").value);
  const high = Number($("#max").value);
  const narrowed = query || state.course || state.sort || low > 0 || high < 100;

  try {
    let rows, found, call;
    if (!narrowed) {
      state.page = Math.min(state.page, Math.max(1, Math.ceil(state.students.length / limit)));
      const result = await request(`/paginate?page=${state.page}&limit=${limit}`);
      rows = result.data.students;
      found = result.data.total_students;
      call = result.call;
    } else {
      let matches;
      if (state.sort) {
        const result = await request(`/sort?sort_by=${state.sort}&order=${state.order}`);
        matches = result.data;
        call = result.call;
      } else {
        const path = state.course ? `/filter?${new URLSearchParams({ course: state.course })}` : "/stud";
        const result = await request(path);
        matches = toRows(result.data);
        call = result.call;
      }
      matches = matches.filter((s) =>
        (!state.course || s.course.toLowerCase() === state.course.toLowerCase()) &&
        s.marks >= low && s.marks <= high &&
        `${s.id} ${s.name} ${s.email}`.toLowerCase().includes(query));
      found = matches.length;
      state.page = Math.min(state.page, Math.max(1, Math.ceil(found / limit)));
      rows = matches.slice((state.page - 1) * limit, state.page * limit);
    }
    if (mine !== loadNumber) return;
    renderTable(rows);
    renderPager(found, limit);
    $("#endpoint").innerHTML =
      `<span><b>${call.method}</b> ${esc(call.path)}</span><span>${call.status} · ${call.ms} ms</span>`;
  } catch (error) {
    if (mine !== loadNumber) return;
    $("#table").innerHTML = `<p class="empty">${esc(error.message)}</p>`;
    $("#endpoint").textContent = "Request failed";
    renderPager(0, limit);
  }
}

/* ---------- Rendering ---------- */
function renderCards() {
  const list = state.students;
  const total = list.length;
  const top = [...list].sort((a, b) => b.marks - a.marks)[0];
  const counts = Object.keys(GRADES).map((g) => [g, list.filter((s) => s.grade === g).length]);
  const failing = list.filter((s) => s.grade === "F").length;
  const age = total ? list.reduce((sum, s) => sum + s.age, 0) / total : 0;
  const card = (label, body) => `<div class="card"><p class="label">${label}</p>${body}</div>`;

  $("#cards").innerHTML =
    card("Students", `<p class="big">${total}</p><p class="muted">across ${courseNames().length} courses · avg age ${age.toFixed(1)}</p>`) +
    card("Class average", `<p class="big">${average(list).toFixed(1)}</p><p class="muted">${total - failing} of ${total} passing (60+)</p>`) +
    card("Top scorer", `<p class="big">${top ? top.marks : "–"}</p><p class="muted">${top ? esc(`${top.name} · ${top.course}`) : "No students yet"}</p>`) +
    card("Grade spread",
      `<div class="spread">${counts.map(([g, n]) => (n ? `<div style="flex:${n};background:${GRADES[g]}"></div>` : "")).join("")}</div>
       <p class="muted">${counts.map(([g, n]) => `<span style="color:${GRADES[g]}">■</span> ${g} ${n}`).join(" ")}</p>`);
}

function renderChips() {
  $("#course-chips").replaceChildren(...courseNames().map((name) => {
    const chip = document.createElement("button");
    chip.className = `chip${state.course === name ? " on" : ""}`;
    chip.textContent = name;
    chip.onclick = () => {
      state.course = state.course === name ? "" : name;
      state.page = 1;
      renderChips();
      loadRoster();
    };
    return chip;
  }));
  $$("#sort-chips .chip").forEach((c) => c.classList.toggle("on", c.dataset.sort === state.sort));
  $$("#order-chips .chip").forEach((c) => {
    c.classList.toggle("on", c.dataset.order === state.order);
    c.disabled = !state.sort;
  });
}

function renderTable(rows) {
  if (!rows.length) {
    $("#table").innerHTML = `<p class="empty">${state.students.length ? "No students match." : "No students to show."}</p>`;
    return;
  }
  $("#table").innerHTML = `<table>
    <thead><tr><th>ID</th><th>Name</th><th>Course</th><th>Age</th><th>Marks</th><th>Grade</th></tr></thead>
    <tbody>${rows.map((s) => `<tr tabindex="0" data-id="${esc(s.id)}" class="${s.id === state.selected ? "on" : ""}">
      <td>${esc(s.id)}</td><td>${esc(s.name)}</td><td>${esc(s.course)}</td><td>${s.age}</td>
      <td><span class="bar"><i style="width:${s.marks}%"></i></span>${s.marks}</td><td>${s.grade}</td></tr>`).join("")}
    </tbody></table>`;
  $$("#table tbody tr").forEach((row) => {
    row.onclick = () => select(row.dataset.id);
    row.onkeydown = (e) => { if (e.key === "Enter") select(row.dataset.id); };
  });
}

function renderPager(found, limit) {
  const pages = Math.max(1, Math.ceil(found / limit));
  $("#page-info").textContent = `${found} students · page ${state.page} of ${pages}`;
  $("#prev").disabled = state.page <= 1;
  $("#next").disabled = state.page >= pages;
}

function select(id) {
  state.selected = id;
  $$("#table tbody tr").forEach((row) => row.classList.toggle("on", row.dataset.id === id));
  renderProfile();
}

function renderProfile() {
  const s = state.students.find((item) => item.id === state.selected);
  if (!s) {
    $("#profile").innerHTML = `<div class="card empty">No profile open.</div>`;
    return;
  }
  const peers = state.students.filter((p) => p.course.toLowerCase() === s.course.toLowerCase());
  const rank = (list) => 1 + list.filter((p) => p.marks > s.marks).length;
  const diff = s.marks - average(state.students);

  $("#profile").innerHTML = `<div class="card">
      <p class="label">${esc(s.id)}</p><p class="big">${esc(s.name)}</p>
      <div class="row">
        <div class="ring" style="background:conic-gradient(${GRADES[s.grade]} ${s.marks}%, #333 0)"><span>${s.marks}</span></div>
        <p class="muted"><b style="color:${GRADES[s.grade]}">${s.grade}</b><br>
          #${rank(state.students)} of ${state.students.length} overall<br>#${rank(peers)} of ${peers.length} in course</p>
      </div>
      <p class="field"><b>Course</b><span>${esc(s.course)}</span></p>
      <p class="field"><b>Age</b><span>${s.age}</span></p>
      <p class="field"><b>Email</b><span>${esc(s.email)}</span></p>
      <p class="muted">vs class average (${average(state.students).toFixed(1)}): ${diff >= 0 ? "+" : ""}${diff.toFixed(1)}</p>
    </div>
    <div class="profile-actions">
      <button class="btn" id="edit-btn">Edit</button><button class="btn" id="delete-btn">Delete</button>
    </div>`;
  $("#edit-btn").onclick = () => openForm(s);
  $("#delete-btn").onclick = () => {
    $("#delete-text").textContent = `${s.name} (${s.id}) will be removed. This cannot be undone.`;
    $("#delete-dialog").showModal();
  };
}

function renderInsights() {
  const groups = courseNames().map((name) => [name, state.students.filter((s) => s.course === name)]);
  const chart = (title, value, max) => `<p class="label">${title}</p><div class="bars">${groups.map(([name, list]) =>
    `<span>${esc(name)}</span><span class="bar"><i style="width:${(value(list) / max) * 100}%"></i></span>
     <span>${Number(value(list).toFixed(1))}</span>`).join("")}</div>`;
  $("#tab-insights").innerHTML = groups.length
    ? chart("Average marks by course", average, 100) +
      chart("Students per course", (list) => list.length, state.students.length)
    : `<p class="empty">Add students to see insights.</p>`;
}

function renderActivity() {
  $("#tab-activity").innerHTML = `<div class="table-box"><table>
    <thead><tr><th>Time</th><th>Method</th><th>Path</th><th>Status</th><th>ms</th></tr></thead>
    <tbody>${state.log.map((c) => `<tr><td>${c.time}</td><td>${c.method}</td><td>${esc(c.path)}</td><td>${c.status}</td><td>${c.ms}</td></tr>`).join("")}</tbody>
  </table></div>`;
}

/* ---------- Add / Edit / Delete ---------- */
const FIELDS = ["id", "name", "age", "course", "marks", "email"];

function openForm(student = null) {
  state.editing = student;
  form.reset();
  $("#form-error").textContent = "";
  $("#form-title").textContent = student ? "Edit student" : "New student";
  form.elements.id.readOnly = Boolean(student);
  if (student) FIELDS.forEach((key) => (form.elements[key].value = student[key]));
  $("#student-dialog").showModal();
}

// Quick checks for friendly messages. The backend still does the real validation.
function validate(s) {
  const whole = (value, min, max) => Number.isInteger(Number(value)) && value >= min && value <= max;
  if (FIELDS.some((key) => s[key] === "")) return "Please fill in every field.";
  if (!state.editing && !/^[\p{L}\p{N}_-]+$/u.test(s.id)) return "Student ID may contain only letters, numbers, '-' and '_'.";
  if (s.name.length < 2) return "Name needs at least 2 characters.";
  if (!whole(s.age, 1, 100)) return "Age must be a whole number from 1 to 100.";
  if (!whole(s.marks, 0, 100)) return "Marks must be a whole number from 0 to 100.";
  if (!form.elements.email.checkValidity()) return "Enter a valid email address.";
  return "";
}

form.onsubmit = async (event) => {
  event.preventDefault();
  const student = Object.fromEntries(FIELDS.map((key) => [key, form.elements[key].value.trim()]));
  $("#form-error").textContent = validate(student);
  if ($("#form-error").textContent) return;
  student.age = Number(student.age);
  student.marks = Number(student.marks);

  const save = form.querySelector(".light");
  save.disabled = true;
  try {
    const old = state.editing;
    if (old) {
      const changes = Object.fromEntries(
        Object.entries(student).filter(([key, value]) => key !== "id" && value !== old[key]));
      await request(studentPath("/update", old.id), "PUT", changes);
    } else {
      await request("/create", "POST", student);
    }
    state.selected = old ? old.id : student.id;
    $("#student-dialog").close();
    toast(`Student ${state.selected} saved.`);
    await reload();
  } catch (error) {
    $("#form-error").textContent = error.message;
  } finally {
    save.disabled = false;
  }
};

$("#confirm-delete").onclick = async () => {
  const id = state.selected;
  $("#delete-dialog").close();
  try {
    await request(studentPath("/delete", id), "DELETE");
    state.selected = null;
    toast(`Student ${id} deleted.`);
    await reload();
  } catch (error) {
    toast(error.message);
  }
};

/* ---------- Events ---------- */
const changed = () => { state.page = 1; loadRoster(); };

$("#new-btn").onclick = () => openForm();
$("#refresh").onclick = reload;
$("#base-url").onchange = reload;
$("#search").oninput = changed;
$("#limit").onchange = changed;
$("#prev").onclick = () => { state.page--; loadRoster(); };
$("#next").onclick = () => { state.page++; loadRoster(); };

// Keep the two slider handles from crossing.
["#min", "#max"].forEach((id) => {
  $(id).oninput = () => {
    if (Number($("#min").value) > Number($("#max").value)) {
      $(id === "#min" ? "#max" : "#min").value = $(id).value;
    }
    $("#range-text").textContent = `${$("#min").value} – ${$("#max").value}`;
  };
  $(id).onchange = changed;
});

$$("#sort-chips .chip").forEach((chip) => (chip.onclick = () => {
  state.sort = state.sort === chip.dataset.sort ? "" : chip.dataset.sort;
  renderChips();
  changed();
}));
$$("#order-chips .chip").forEach((chip) => (chip.onclick = () => {
  state.order = chip.dataset.order;
  renderChips();
  changed();
}));

$$("#tabs button").forEach((tab) => (tab.onclick = () => {
  $$("#tabs button").forEach((b) => b.classList.toggle("on", b === tab));
  ["roster", "insights", "activity"].forEach((name) => ($(`#tab-${name}`).hidden = name !== tab.dataset.tab));
}));

$("#find-form").onsubmit = async (event) => {
  event.preventDefault();
  const id = $("#find-id").value.trim();
  if (!id) return;
  if (id.includes("/") || id === "." || id === "..") return toast("That is not a valid Student ID.");
  try {
    await request(studentPath("/stud", id));
    select(id);
    $("#tabs button").click();
  } catch (error) {
    toast(error.message);
  }
};

$$("[data-close]").forEach((b) => (b.onclick = () => b.closest("dialog").close()));
reload();