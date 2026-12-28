import re
import secrets
from flask.testing import FlaskClient
from models import db, User
from test_app import VALID_STUDENT

LOG = "/api/audit-logs"


def test_student_events_and_csv(logged_in_client):
    c = logged_in_client
    sid = c.post("/api/students", json=VALID_STUDENT).json["id"]
    url = f"/api/students/{sid}"
    assert c.put(url, json=dict(VALID_STUDENT, branch="IT")).status_code == 200
    assert c.get("/api/students/export").status_code == 200
    assert c.delete(url).status_code == 204
    rows = c.get(LOG).json["items"]
    assert [(r["action"], r["record_id"]) for r in rows] == [
        ("delete", sid), ("export", None), ("update", sid), ("create", sid)]
    for r in rows:
        assert set(r) == {"id", "action", "record_type", "user_id", "record_id", "created_at"}
        assert r["record_type"] == "student" and r["user_id"] and r["created_at"]


def test_form_events(logged_in_client):
    c = logged_in_client
    assert c.post("/students/add", data=VALID_STUDENT).status_code == 302
    sid = c.get(LOG).json["items"][0]["record_id"]
    c.post(f"/students/{sid}/edit", data=dict(VALID_STUDENT, name="Demo"))
    c.post(f"/students/{sid}/delete")
    assert [r["action"] for r in c.get(LOG).json["items"]] == ["delete", "update", "create"]


def test_course_enrolment_and_cascade(logged_in_client):
    c = logged_in_client
    sid = c.post("/api/students", json=VALID_STUDENT).json["id"]
    cid = c.post("/api/courses", json={"title": "Demo"}).json["id"]
    data = dict(course_id=cid, student_id=sid)
    eid = c.post("/api/enrolments", json=data).json["id"]
    assert c.post("/api/enrolments", json=data).status_code == 409
    assert c.delete(f"/api/enrolments/{eid}").status_code == 204
    assert c.post("/api/enrolments", json=data).status_code == 201
    assert c.delete(f"/api/courses/{cid}").status_code == 204
    assert [(r["action"], r["record_type"]) for r in c.get(LOG).json["items"]] == [
        ("delete", "course"), ("delete", "enrolment"), ("create", "enrolment"),
        ("delete", "enrolment"), ("create", "enrolment"), ("create", "course"),
        ("create", "student")]


def test_pages(logged_in_client):
    c = logged_in_client
    for _ in range(3):
        c.get("/api/students/export")
    page = c.get(LOG + "?per_page=2").json
    assert page["pages"] == 2 and page["total"] == 3
    last = c.get(LOG + "?per_page=2&page=2").json["items"]
    assert len(last) == 1 and page["items"][1]["id"] > last[0]["id"]
    assert c.get(LOG + "?page=0").status_code == 400


def test_guest_and_viewer_denied(app, client):
    assert client.get(LOG).status_code == 401
    with app.app_context():
        viewer = User(name="Reader", email="reader@example.com")
        viewer.set_password(secrets.token_urlsafe())
        db.session.add(viewer)
        db.session.commit()
        uid = str(viewer.id)
    with client.session_transaction() as s:
        s["_user_id"] = uid
    assert client.get(LOG).status_code == 403


def attempt(c, email="demo@example.com", password=None):
    return c.post("/login", data=dict(email=email, password=password or secrets.token_urlsafe()))


def test_block_and_expiry(app, client, monkeypatch):
    clock = [1000]
    monkeypatch.setattr("login_guard.time", lambda: clock[0])
    correct = secrets.token_urlsafe()
    with app.app_context():
        u = User(name="Demo", email="demo@example.com")
        u.set_password(correct)
        db.session.add(u)
        db.session.commit()
    for _ in range(4):
        assert attempt(client).status_code == 200
    fifth = attempt(client, " DEMO@example.com ")
    assert fifth.status_code == 429 and b"15 minutes" in fifth.data
    clock[0] += 899
    assert attempt(client, password=correct).status_code == 429
    assert attempt(client, "other@example.com").status_code == 200
    clock[0] += 1
    assert attempt(client, password=correct).status_code == 302


def test_old_failures_expire(client, monkeypatch):
    monkeypatch.setattr("login_guard.time", lambda: 100)
    for _ in range(4):
        attempt(client)
    monkeypatch.setattr("login_guard.time", lambda: 1001)
    assert attempt(client).status_code == 200


def test_login_requires_csrf(app):
    raw = FlaskClient(app, response_wrapper=app.response_class)
    assert raw.post("/login", data={}).status_code == 400
    token = re.search(rb'name="csrf_token" value="([^"]+)"', raw.get("/login").data)[1]
    assert raw.post("/login", data={"csrf_token": token.decode()}).status_code == 200


def test_fetch_csrf(app, user):
    raw = FlaskClient(app, response_wrapper=app.response_class)
    with raw.session_transaction() as s:
        s["_user_id"] = "1"
    token = re.search(rb'name="csrf-token" content="([^"]+)"', raw.get("/dashboard").data)[1]
    path = "/api/courses"
    data = {"title": "Demo"}
    assert raw.post(path, json=data).status_code == 400
    assert raw.post(path, json=data, headers={"X-CSRFToken": "bad"}).status_code == 400
    assert raw.post(path, json=data, headers={"X-CSRFToken": token.decode()}).status_code == 201
    assert raw.get(LOG).json["total"] == 1
