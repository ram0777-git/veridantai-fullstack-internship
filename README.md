# VeridantAI Full Stack Internship - Intern Profile App

[![Pytest](https://github.com/ram0777-git/veridantai-fullstack-internship/actions/workflows/pytest.yml/badge.svg?branch=main)](https://github.com/ram0777-git/veridantai-fullstack-internship/actions/workflows/pytest.yml)

## Day 8

Use Python 3.12. Run `python -m pip install -r requirements.txt`, then
`python -m pytest -q`. Start a temporary local demo with `python day8_demo.py`.
Only use fictional records. Demo accounts and records expire on shutdown.

* Admins can open `/api/audit-logs?page=1&per_page=10`. Maximum page size is 50.
  The newest entries appear first. Each student, course and enrolment write shares
  a transaction with its audit entry. A CSV export covers all students and has
  a null record ID. Only IDs, action, type and UTC time are logged.
* Five wrong passwords for one normalized email in a rolling 15-minute window
  trigger a 15-minute block. A successful login clears prior failures.
* Flask-WTF checks write requests. POST forms use hidden tokens. JavaScript
  sends X-CSRFToken from the page meta tag with the same session cookie.
  Reload the page if the token expires. Read-only searches use GET.
* Back up the database before running `python day6_migrate.py` in the deployment
  environment. Revision order is day7_roles, day8_audit, day8_login.
  Never commit credentials or run the temporary demo on Render.
* GitHub Actions runs pytest on pushes and pull requests using isolated SQLite
  databases. CI needs no production secrets.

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

## Day 6 - Courses, Enrolments and Dashboard

The dashboard at `/dashboard` uses fetch() for total students, total courses,
total enrolments and an outer-joined count for every course, including courses with
zero enrolments. Logged-in users can add/delete courses and enrol/remove students.
Anonymous reads are supported, but writes require the existing Flask login.
The database enforces unique student/course pairs and cascading foreign keys.

![Day 6 table diagram](screenshots/day6-er-diagram.png)

| Method | Route | Login | Success |
|---|---|---|---|
| GET | /api/courses | No | 200 array |
| POST | /api/courses | Yes | 201 object |
| DELETE | /api/courses/ID | Yes | 204 |
| POST | /api/enrolments | Yes | 201 object |
| DELETE | /api/enrolments/ID | Yes | 204 |
| GET | /api/students/ID/courses | No | 200 array with enrolment_id |
| GET | /api/dashboard | No | 200 statistics |

Course body: `{"title":"Python Basics","description":"Optional text"}`.
Enrolment body: `{"student_id":1,"course_id":1}`.
Errors use `{"error":"message"}` with 400 (bad input), 401 (not logged in),
404 (missing record), and 409 (duplicate enrolment).

### Local demo (Windows VS Code PowerShell)

Activate the virtual environment, install `python -m pip install -r requirements.txt`,
then run `python day6_local.py`. Open http://127.0.0.1:5000/dashboard.
This uses a separate local SQLite file, instance/day6_demo.db, with fictional
records. It does not touch the original database or any DATABASE_URL from your shell.
Register and log in with a fictional account to try writes.

Run `python -m pytest -q` (isolated test databases).

### Existing database upgrade / Render

The Alembic chain contains day5_baseline followed by day6_courses.
For a new database or the exact unversioned Day 5 schema, `python day6_migrate.py`
verifies the schema, stamps only the baseline when appropriate, then upgrades.
It rejects unfamiliar or partial unversioned schemas instead of guessing.
Never stamp head or delete the existing tables. Back up your database first.

For Render, retain the existing SECRET_KEY and persistent DATABASE_URL, and use
`python day6_migrate.py && gunicorn "app:create_app()"` as the start command,
or migrate the database explicitly before deploying with the original start command.
Do not commit any connection URL, password, session cookie or secret.
Only use fictitious student data.

Live dashboard after successful deployment:
https://veridantai-fullstack-internship-pvkk.onrender.com/dashboard

Capture real dashboard and pytest screenshots after verifying the live deployment.

## Day 7 - User Roles, Course Search and CSV Export

### Day 6 Migration and Enrolment API

The migration script upgrades the database schema without deleting existing student records. It checks the current database revision and creates the courses and enrolments tables when required.

The enrolment table connects students and courses using foreign keys. A student can join multiple courses, and a course can contain multiple students.

The enrolment API validates student and course IDs before creating a record. A unique constraint prevents duplicate enrolments. Invalid requests return appropriate HTTP error responses.

## Day 9 - Student support

Run the existing migration entry point `python day6_migrate.py` against the intended database after backing it up. Revision `day9_tickets` follows `day8_login`. For a disposable local demo, use `python day8_demo.py` instead and use fictional records only.

- Sign in and open **My tickets** at `/tickets`. Submit a request at `/tickets/new`. Only its owner and admins can read the thread.
- Admins can open `/admin/tickets`, filter by category and status, reply and mark tickets Open, In Progress or Resolved. Each list shows ten tickets per page.
- The admin table at `/admin/audit-logs` links to the existing `/api/audit-logs` JSON endpoint. Ticket actions record identifiers and timestamps without subjects, messages or replies.
- Run `python -m pytest -q` to check access control, CSRF, validation, filters, pagination, reply history and audit events.

### Day 9 screenshots

Local demonstration with fictional data.

| My tickets | Admin queue |
|---|---|
| ![My tickets](screenshots/day9/day9-my-tickets.png) | ![Admin queue](screenshots/day9/day9-admin-tickets.png) |
| ![Ticket reply](screenshots/day9/day9-ticket-reply.png) | ![Audit log](screenshots/day9/day9-audit-log.png) |

## Day 10 - Notifications and support dashboard

The existing migration launcher advances day9_tickets to day10_notifications.
Use fictional data only. Run the test suite with `python -m pytest -q`.

- Open **Notifications** at `/notifications` to see your own updates, newest first. Each admin save produces one notice with a ticket link and no private content. Mark one or all as read using CSRF-protected POST forms.
- Open **Support dashboard** at `/admin/support` as an admin. Status and category links open filtered queues. Unresolved tickets older than 48 hours include Open and In Progress, ordered oldest first.
- Average resolution time covers currently resolved tickets from creation to the latest resolution. Reopening clears resolved_at. Older records use the most recent audited status change. Missing times are excluded.
