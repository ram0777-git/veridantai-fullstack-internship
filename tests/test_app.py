from models import db, Student

VALID_STUDENT = {
    "name": "Asha",
    "email": "asha@example.com",
    "college": "Raghu Engineering College",
    "branch": "CSE",
}


def test_get_students_api_returns_200(client):
    response = client.get("/api/students")
    assert response.status_code == 200
    assert response.get_json() == {"items": [], "page": 1, "total": 0, "pages": 0}


def test_post_valid_student_returns_201(logged_in_client):
    response = logged_in_client.post("/api/students", json=VALID_STUDENT)
    assert response.status_code == 201
    assert response.get_json()["email"] == "asha@example.com"


def test_post_bad_email_returns_400(logged_in_client):
    data = dict(VALID_STUDENT, email="not-an-email")
    response = logged_in_client.post("/api/students", json=data)
    assert response.status_code == 400
    assert "Please enter a valid email address." in response.get_json()["error"]


def test_post_non_text_field_returns_400(logged_in_client):
    data = dict(VALID_STUDENT, name=12345)
    response = logged_in_client.post("/api/students", json=data)
    assert response.status_code == 400
    assert "Name must be text." in response.get_json()["error"]


def test_post_api_while_logged_out_returns_401(client):
    response = client.post("/api/students", json=VALID_STUDENT)
    assert response.status_code == 401


def test_add_student_while_logged_out_redirects_to_login(client):
    response = client.get("/students/add")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_login_with_wrong_password_fails(client, user):
    response = client.post("/login", data={"email": "test@example.com", "password": "wrong"})
    assert response.status_code == 200
    assert b"Invalid email or password." in response.data
    # still logged out, so a protected page redirects to login
    assert client.get("/students/add").status_code == 302


def test_login_with_correct_password_works(client, user):
    response = client.post("/login", data={"email": "test@example.com", "password": "secret123"})
    assert response.status_code == 302
    assert client.get("/students/add").status_code == 200


def test_student_list_is_paginated_10_per_page(logged_in_client, app):
    client = logged_in_client
    with app.app_context():
        for i in range(12):
            db.session.add(Student(name=f"Student {i}", email=f"s{i}@example.com",
                                   college="Raghu", branch="CSE"))
        db.session.commit()
    page1 = client.get("/students")
    page2 = client.get("/students?page=2")
    assert b"Page 1 of 2" in page1.data
    assert page1.data.count(b"Edit</a>") == 10
    assert page2.data.count(b"Edit</a>") == 2


def test_unknown_page_shows_friendly_404(client):
    response = client.get("/this-page-does-not-exist")
    assert response.status_code == 404
    assert b"Page not found" in response.data
