import csv
import io
import pytest

from models import db, User, Student, Course, Enrolment


@pytest.fixture
def viewer_client(app, client):
    with app.app_context():
        user = User(
            name="Demo Viewer",
            email="viewer@example.com"
        )
        user.set_password("test-password")
        db.session.add(user)
        db.session.commit()

    client.post("/login", data={
        "email": "viewer@example.com",
        "password": "test-password"
    })
    return client


@pytest.fixture
def sample_data(app):
    with app.app_context():
        first = Student(
            name="Demo Student A",
            email="student-a@example.com",
            college="Demo College",
            branch="CSE"
        )
        second = Student(
            name="=2+2",
            email="student-b@example.com",
            college="Demo College",
            branch="ECE"
        )
        python = Course(title="Python Basics")
        java = Course(title="Java Basics")

        db.session.add_all([first, second, python, java])
        db.session.flush()

        db.session.add(Enrolment(
            student_id=first.id,
            course_id=python.id
        ))

        db.session.commit()


def test_default_viewer_role(app):
    with app.app_context():
        user = User(
            name="New User",
            email="new@example.com"
        )
        user.set_password("test-password")
        db.session.add(user)
        db.session.commit()
        assert user.role == "viewer"
        assert not user.is_admin


def test_viewer_cannot_add_student(viewer_client):
    response = viewer_client.post("/api/students", json={})
    assert response.status_code == 403
    assert response.is_json


def test_viewer_cannot_edit_student(viewer_client):
    response = viewer_client.put("/api/students/1", json={})
    assert response.status_code == 403


def test_viewer_cannot_delete_student(viewer_client):
    response = viewer_client.delete("/api/students/1")
    assert response.status_code == 403


def test_viewer_cannot_create_course(viewer_client):
    response = viewer_client.post(
        "/api/courses", json={"title": "Python"}
    )
    assert response.status_code == 403


def test_admin_can_create_course(logged_in_client):
    response = logged_in_client.post(
        "/api/courses", json={"title": "Python"}
    )
    assert response.status_code == 201


def test_branch_filter(client, sample_data):
    response = client.get("/api/students?branch=CSE")
    data = response.get_json()
    assert data["total"] == 1
    assert data["items"][0]["branch"] == "CSE"


def test_course_filter(client, sample_data):
    response = client.get("/api/students?course=Python")
    data = response.get_json()
    assert data["total"] == 1
    assert data["items"][0]["name"] == "Demo Student A"


def test_combined_filters(client, sample_data):
    response = client.get(
        "/api/students?course=Python&branch=ECE"
    )
    assert response.get_json()["total"] == 0


def test_course_search(client, sample_data):
    response = client.get("/api/courses?search=Python")
    data = response.get_json()
    assert data["total"] == 1
    assert data["items"][0]["title"] == "Python Basics"


def test_course_pagination(client, sample_data):
    response = client.get("/api/courses?page=1&per_page=1")
    data = response.get_json()
    assert len(data["items"]) == 1
    assert data["pages"] == 2


def test_viewer_csv_blocked(viewer_client):
    response = viewer_client.get("/api/students/export")
    assert response.status_code == 403
    assert response.is_json


def test_admin_csv_export(logged_in_client, sample_data):
    response = logged_in_client.get("/api/students/export")
    assert response.status_code == 200
    assert response.mimetype == "text/csv"

    rows = list(csv.DictReader(
        io.StringIO(response.get_data(as_text=True))
    ))

    assert len(rows) == 2
    assert rows[0]["Courses"] == "Python Basics"


@pytest.mark.parametrize("value", [
    "=2+2", "+123", "-123", "@SUM(A1)", " =2+2"
])
def test_csv_formula_protection(value):
    from routes import safe_csv_cell
    assert safe_csv_cell(value) == "'" + value


def test_csv_export_formula_protection(
    logged_in_client, sample_data
):
    response = logged_in_client.get("/api/students/export")

    rows = list(csv.DictReader(
        io.StringIO(response.get_data(as_text=True))
    ))

    assert rows[1]["Name"] == "'=2+2"


def test_live_page_viewer_read_only(viewer_client):
    response = viewer_client.get("/students/live")
    assert response.status_code == 200
    assert b'data-is-admin="false"' in response.data
    assert b'id="student-form"' not in response.data
    assert b"Viewer access: Read-only permissions." in response.data


def test_live_page_admin_controls(logged_in_client):
    response = logged_in_client.get("/students/live")
    assert response.status_code == 200
    assert b'data-is-admin="true"' in response.data
    assert b'id="student-form"' in response.data
    assert b"<th>Actions</th>" in response.data


def test_live_page_guest_read_only(client):
    response = client.get("/students/live")
    assert response.status_code == 200
    assert b'data-is-admin="false"' in response.data
    assert b'id="student-form"' not in response.data
