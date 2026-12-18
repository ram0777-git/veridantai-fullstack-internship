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
Set a secret key before running (PowerShell). If it is not set, a development key is used.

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
