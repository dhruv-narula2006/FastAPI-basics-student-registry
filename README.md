# Student Registry

A beginner-friendly Student Management System: one **FastAPI** backend with two independent frontends, one in **Streamlit** and one in **HTML, CSS and vanilla JavaScript**. Records are stored in a JSON file.

## Screenshots

### Streamlit
![Streamlit frontend](screenshots/streamlit1.png)
![Streamlit frontend](screenshots/streamlit2.png)

### HTML, CSS and JavaScript
![HTML frontend](screenshots/html1.png)
![HTML frontend](screenshots/html2.png)
![HTML frontend](screenshots/html3.png)


## Features

Both frontends offer:

- Add, view, edit and delete students
- Stat cards: total students, class average, top scorer and grade spread
- Search by name, email or ID, and quick find by ID
- Filter by course and marks range
- Sort by marks, name or age, ascending or descending
- Pagination (5, 10, 20 or 50 per page)
- Student profile with overall and course rank
- Insights tab with course-wise charts
- Activity tab logging each API call with status and time taken

## Tech stack

| Part | Tools |
|---|---|
| Backend | Python, FastAPI, Pydantic, Uvicorn |
| Frontend 1 | Streamlit, Requests |
| Frontend 2 | HTML, CSS, JavaScript (Fetch API) |
| Storage | `student.json` |

## Project structure

```
project/
├── web/                  # HTML, CSS and JavaScript frontend
│   ├── index.html
│   ├── script.js
│   └── style.css
├── .streamlit/
│   └── config.toml       # Streamlit dark theme
├── screenshots/
├── app.py                # Streamlit frontend
├── main.py               # FastAPI backend
├── pydantic_demo.py      # Pydantic practice script, not needed to run the app
├── student.json          # data storage
├── requirements.txt
└── README.md
```

## Getting started

You need Python 3.10 or newer. From the project folder:

```bash
python -m venv venv
venv\Scripts\activate            # Windows
# source venv/bin/activate       # macOS / Linux
pip install -r requirements.txt
```

Start each app in its own terminal, from the project folder, with the virtual environment activated.

### 1. Backend (start this first)

```bash
uvicorn main:app --reload
```

API: http://127.0.0.1:8000 · Interactive docs: http://127.0.0.1:8000/docs

### 2. Streamlit frontend

```bash
streamlit run app.py
```

Open http://localhost:8501

### 3. HTML frontend

```bash
python -m http.server 5500 --directory web
```

Open http://127.0.0.1:5500

VS Code Live Server also works: open only the `web` folder in VS Code, then right-click `index.html` and choose **Open with Live Server**. Opening the whole project would reload the page every time `student.json` changes.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Home message |
| GET | `/hello` | Hello page |
| GET | `/stud` | All students |
| GET | `/stud/{student_id}` | One student |
| GET | `/filter?course=Python` | Filter by course |
| GET | `/sort?sort_by=marks&order=desc` | Sort students |
| GET | `/paginate?page=1&limit=2` | One page of students |
| POST | `/create` | Add a student |
| PUT | `/update/{student_id}` | Update a student |
| DELETE | `/delete/{student_id}` | Delete a student |

Example body for `POST /create`:

```json
{
  "id": "S008",
  "name": "Asha Verma",
  "age": 21,
  "course": "Python",
  "marks": 88,
  "email": "asha@example.com"
}
```

`PUT` takes only the fields you want to change.

## Validation and grades

| Field | Rule |
|---|---|
| `name` | 2 to 50 characters, letters and spaces only, saved in title case |
| `age` | 1 to 100 on create, 1 to 99 on update |
| `course` | Up to 50 characters |
| `marks` | 0 to 100 |
| `email` | Valid email address |

The backend calculates grades, so you never enter them:

| Marks | 90+ | 80–89 | 70–79 | 60–69 | Below 60 |
|---|---|---|---|---|---|
| Grade | A+ | A | B | C | F |

Errors: `400` duplicate ID, `404` unknown ID or invalid sort option, `422` invalid data.

## How the frontends talk to FastAPI

- **Streamlit** calls the API from Python with `requests`, so CORS does not apply.
- **HTML/JavaScript** calls it from the browser with `fetch`. The backend allows `localhost:5500` and `127.0.0.1:5500` through CORS. If you use another port, add it in `main.py`.
- The backend cannot combine filtering, sorting and search, so each frontend calls one endpoint and applies the remaining conditions itself.

## Troubleshooting

| Problem | Fix |
|---|---|
| "Cannot reach the backend" | Check that Uvicorn is running and read its terminal for errors |
| `student.json` not found | Run Uvicorn from the project folder |
| HTML page is blocked by CORS | Serve it on port 5500 |
| Streamlit theme not applied | Keep `config.toml` inside `.streamlit/` and restart Streamlit from the project folder |

## Known limitations

- Age 100 is accepted on create but rejected on update.
- Sending `null` for a field in `PUT` returns a 500 error.
- Simultaneous writes can overwrite each other, because storage is a JSON file.
- There is no authentication, so use it for learning only.
