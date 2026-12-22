# VeridantAI Full Stack Internship - Intern Profile App

A small Flask app with a home page and a JSON profile API.

## Setup
1. Clone the repo and open the folder
2. python -m venv venv
3. venv\Scripts\activate
4. pip install -r requirements.txt

## Run
python app.py
Then open http://127.0.0.1:5000

## Routes
- `/` : profile home page
- `/api/profile` : profile data as JSON

## Author
Ramanugula Rama Sai Durga - Full Stack Development Intern, VeridantAI
## Day 2 - Student Registration (CRUD)
Install: pip install -r requirements.txt, then run python app.py.

### Routes
- /students : list and search by name (?q=)
- /students/add : add a student
- /students/<id>/edit : edit a student
- /students/<id>/delete : delete (POST, asks confirmation)
- GET /api/students : all students as JSON
- POST /api/students : add a student from JSON

## Day 2 Screenshots
![Student list](screenshots/list.png)
![Add student](screenshots/add.png)
![Edit student](screenshots/edit.png)
![API response](screenshots/api.png)
![Profile page](screenshots/profile.png)

## Day 3 - Login, Protected Routes, Pagination and Tests

### Configuration
Set a secret key before running (PowerShell). The app will not start without it.

    $env:SECRET_KEY = "put-a-long-random-text-here"

### Routes
- `/register` : create an account (passwords are hashed)
- `/login` and POST `/logout` : log in and out
- `/students` : public list, 10 per page (`?page=2&q=name`)
- `/students/add`, `/students/ID/edit`, `/students/ID/delete` : login required
- GET `/api/students` : public
- POST `/api/students` : login required (401 JSON when logged out, 400 JSON for invalid data)

### Run the tests
The tests use a separate in-memory database, not students.db.

    pip install -r requirements.txt
    pytest

### Day 3 Screenshots
![Register](screenshots/register.png)
![Login](screenshots/login.png)
![Paginated list](screenshots/students-page.png)
![pytest output](screenshots/pytest.png)

## Day 4 - Complete REST API and Deployment

**Live URL:** https://veridantai-fullstack-internship-pvkk.onrender.com

Log in first with a form POST to `/login` (`email`, `password`); the session cookie is then used.
Student body: `{"name", "email", "college", "branch"}`. API errors are `{"error": "..."}`.

| Method | URL | Login | Request body | Responses |
|---|---|---|---|---|
| GET | /api/students?search=&page=&per_page= (max 50) | No | none | 200 {items, page, total, pages}, 400 |
| GET | /api/students/<id> | No | none | 200, 404 |
| POST | /api/students | Yes | student | 201, 400, 401 |
| PUT | /api/students/<id> | Yes | student | 200, 400, 401, 404 |
| DELETE | /api/students/<id> | Yes | none | 204, 401, 404 |

Any API route can also return 405 or 500.

Deploy (Render): build `pip install -r requirements.txt`, start `gunicorn "app:create_app()"`,
and set `SECRET_KEY` as an environment variable. Free tier data resets on restart.


### Day 4 test results
![Day 4 pytest output](screenshots/pytest-day4.png)

## Day 5 - PostgreSQL and a Dynamic Front End

**Live page:** https://veridantai-fullstack-internship-pvkk.onrender.com/students/live

- `/students/live` loads students with `fetch()` from `GET /api/students` and updates the table without a page reload: debounced search, Previous/Next, and add, edit and delete through the API.
- Loading, "No students found" and API error messages are shown on the page. Values are inserted with `textContent`, and the add, edit and delete controls are hidden when you are not logged in (the API still returns 401).

### Environment variables
| Name | Needed | Meaning |
|---|---|---|
| `SECRET_KEY` | Always | Long random text. The app will not start without it. |
| `DATABASE_URL` | On the live site | PostgreSQL connection string. If it is not set, local SQLite is used (development and tests only). Never commit it. |
| `PYTHON_VERSION` | On Render | `3.12.10` |

### Run locally
    pip install -r requirements.txt
    $env:SECRET_KEY = "put-a-long-random-text-here"
    python app.py

To use PostgreSQL locally, also set `$env:DATABASE_URL = "your connection string"` first.
Tests use an in-memory SQLite database: `pytest`
