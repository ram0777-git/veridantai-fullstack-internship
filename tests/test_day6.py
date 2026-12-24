from pathlib import Path

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from flask_migrate import upgrade
from app import create_app
from models import db, Student, Course, Enrolment
from day6_migrate import migrate_database
from test_app import VALID_STUDENT


@pytest.fixture
def example(logged_in_client):
    student = logged_in_client.post("/api/students", json=VALID_STUDENT)
    course = logged_in_client.post("/api/courses", json={"title": "Python", "description": "Demo"})
    assert student.status_code == course.status_code == 201
    return logged_in_client, student.json["id"], course.json["id"]


def enrol(client, student, course):
    return client.post("/api/enrolments", json={"student_id": student, "course_id": course})


def test_courses_and_creation(example):
    client, _, course = example
    assert client.get("/api/courses").json == [{"id": course, "title": "Python", "description": "Demo"}]


@pytest.mark.parametrize("method,path", [
    ("POST", "/api/courses"), ("DELETE", "/api/courses/1"),
    ("POST", "/api/enrolments"), ("DELETE", "/api/enrolments/1"),
])
def test_logged_out_mutations(client, method, path):
    response = client.open(path, method=method, json={})
    assert response.status_code == 401 and "error" in response.json


@pytest.mark.parametrize("body", [{"title": ""}, {"title": 123}, [], {"title": "x" * 151}, {"title": "OK", "description": None}])
def test_bad_course(logged_in_client, body):
    response = logged_in_client.post("/api/courses", json=body)
    assert response.status_code == 400 and "error" in response.json


def test_duplicate_enrolment(example):
    client, student, course = example
    assert enrol(client, student, course).status_code == 201
    duplicate = enrol(client, student, course)
    assert duplicate.status_code == 409 and "error" in duplicate.json
    assert client.get("/api/dashboard").json["total_enrolments"] == 1


def test_invalid_and_missing_ids(example):
    client, student, course = example
    assert enrol(client, True, course).status_code == 400
    assert enrol(client, student, "1").status_code == 400
    assert enrol(client, 9999, course).status_code == 404
    assert enrol(client, student, 9999).status_code == 404
    assert client.get("/api/students/9999/courses").status_code == 404
    assert client.delete("/api/courses/9999").status_code == 404
    assert client.delete("/api/enrolments/9999").status_code == 404


def test_lookup_and_remove(example):
    client, student, course = example
    result = enrol(client, student, course)
    assert result.status_code == 201
    rows = client.get(f"/api/students/{student}/courses").json
    assert rows[0]["title"] == "Python"
    assert rows[0]["enrolment_id"] == result.json["id"]
    assert client.delete(f"/api/enrolments/{result.json['id']}").status_code == 204
    assert client.get(f"/api/students/{student}/courses").json == []


def test_dashboard_counts_and_zero_course(example):
    client, student, course = example
    enrol(client, student, course)
    client.post("/api/courses", json={"title": "Empty course"})
    data = client.get("/api/dashboard").json
    assert (data["total_students"], data["total_courses"], data["total_enrolments"]) == (1, 2, 1)
    assert [row["count"] for row in data["enrolments_per_course"]] == [1, 0]


def test_course_delete_cascades(example):
    client, student, course = example
    enrol(client, student, course)
    assert client.delete(f"/api/courses/{course}").status_code == 204
    assert client.get(f"/api/students/{student}/courses").json == []
    assert client.get("/api/dashboard").json["total_enrolments"] == 0


def test_student_delete_cascades(example):
    client, student, course = example
    enrol(client, student, course)
    assert client.delete(f"/api/students/{student}").status_code == 204
    assert client.get("/api/dashboard").json["total_enrolments"] == 0


def test_database_constraints(app):
    with app.app_context():
        student = Student(**VALID_STUDENT)
        course = Course(title="Python")
        db.session.add_all([student, course])
        db.session.commit()
        student_id, course_id = student.id, course.id
        db.session.add(Enrolment(student_id=student_id, course_id=course_id))
        db.session.commit()
        db.session.add(Enrolment(student_id=student_id, course_id=course_id))
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()
        db.session.add(Enrolment(student_id=999, course_id=course_id))
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_dashboard_page_and_safe_script(client, logged_in_client):
    # logged_in_client shares client; check a fresh anonymous session after logout.
    page = logged_in_client.get("/dashboard")
    assert page.status_code == 200 and b"course-form" in page.data
    logged_in_client.post("/logout")
    page = client.get("/dashboard")
    assert page.status_code == 200 and b"course-form" not in page.data
    script = (Path(__file__).parent.parent / "static/dashboard.js").read_text(encoding="utf-8")
    assert "fetch(" in script and "innerHTML" not in script


def new_db(tmp_path):
    return create_app({"SECRET_KEY": "migration-test-only",
                       "SQLALCHEMY_DATABASE_URI": "sqlite:///" + (tmp_path / "db.sqlite").as_posix()})


def test_migrate_fresh_database(tmp_path):
    app = new_db(tmp_path)
    migrate_database(app)
    migrate_database(app)
    with app.app_context():
        assert {"student", "users", "courses", "enrolments", "alembic_version"} <= set(inspect(db.engine).get_table_names())


def test_migrate_legacy_preserves_data(tmp_path):
    app = new_db(tmp_path)
    with app.app_context():
        # Simulate the original create_all() from Day 5, without migration history.
        from sqlalchemy import MetaData, Table
        legacy = MetaData()
        Student.__table__.to_metadata(legacy)
        users = db.metadata.tables["users"]
        Table("users", legacy, *[
            c._copy() for c in users.columns
            if c.name != "role"
        ])
        legacy.create_all(db.engine)
        db.session.add(Student(**VALID_STUDENT))
        db.session.commit()
    migrate_database(app)
    with app.app_context():
        assert Student.query.one().email == VALID_STUDENT["email"]
        assert Course.query.count() == 0


def test_migrate_refuses_unknown_legacy_schema(tmp_path):
    app = new_db(tmp_path)
    with app.app_context():
        with db.engine.begin() as connection:
            connection.exec_driver_sql("CREATE TABLE student (id INTEGER PRIMARY KEY)")
            connection.exec_driver_sql("CREATE TABLE users (id INTEGER PRIMARY KEY)")
    with pytest.raises(RuntimeError, match="Unexpected"):
        migrate_database(app)
