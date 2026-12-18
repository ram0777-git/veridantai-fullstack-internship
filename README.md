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
