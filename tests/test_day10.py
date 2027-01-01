from datetime import timedelta
import pytest
from flask.testing import FlaskClient
from models import db, User, Ticket, Notification, utcnow


@pytest.fixture
def desk(app, user):
    with app.app_context():
        people = [User(name=n, email=n+"@example.com", password_hash="!", role="viewer")
                  for n in ("Aster", "Brook")]
        db.session.add_all(people)
        db.session.flush()
        for person in people:
            db.session.add(Ticket(user_id=person.id, subject="Private subject",
                                  category="Course", message="Private question"))
        db.session.commit()
        return tuple(p.id for p in people)


def act(c, uid):
    with c.session_transaction() as s:
        s.clear()
        s["_user_id"] = str(uid)
    return c


def update(c, **data):
    assert act(c, 1).post("/admin/tickets/1", data=data).status_code == 302


def test_notice_owner_only(client, desk):
    a, b = desk
    update(client, reply="Private answer")
    page = act(client, a).get("/notifications").data
    assert b"Notifications (1)" in page and b'href="/tickets/1"' in page
    assert b"Private" not in page and b"Support replied." in page
    other = act(client, b).get("/notifications").data
    assert b"Ticket #1" not in other and b"Notifications (0)" in other
    assert client.post("/notifications/1/read").status_code == 404
    assert b"Notifications (1)" in act(client, a).get("/").data


def test_mark_one_and_all(client, desk):
    a, b = desk
    update(client, status="In Progress")
    update(client, reply="Another answer")
    client.post("/admin/tickets/2", data={"reply": "Second owner"})
    assert act(client, a).post("/notifications/1/read").status_code == 302
    assert b"Notifications (1)" in client.get("/notifications").data
    assert client.post("/notifications/read-all").status_code == 302
    assert b"Notifications (0)" in client.get("/notifications").data
    assert b"Notifications (1)" in act(client, b).get("/notifications").data


def test_resolution_clock(app, client, desk):
    update(client, status="Resolved", reply="Done")
    with app.app_context():
        stamp = db.session.get(Ticket, 1).resolved_at
        assert stamp and Notification.query.count() == 1
        assert "Resolved" in Notification.query.one().text
    update(client, reply="Follow-up")
    with app.app_context():
        assert db.session.get(Ticket, 1).resolved_at == stamp
    update(client, status="In Progress")
    with app.app_context():
        assert db.session.get(Ticket, 1).resolved_at is None
    update(client, status="Resolved")
    update(client, status="Open")
    with app.app_context():
        assert db.session.get(Ticket, 1).resolved_at is None


def test_no_notice_on_invalid_change(app, client, desk):
    assert act(client, 1).post("/admin/tickets/1", data={"status": "Wrong"}).status_code == 400
    with app.app_context():
        assert Notification.query.count() == 0


def test_notice_pages(app, client, desk):
    with app.app_context():
        db.session.add_all([Notification(user_id=desk[0], ticket_id=1, text=f"Event-{i}!")
                            for i in range(11)])
        db.session.commit()
    first = act(client, desk[0]).get("/notifications").data
    assert b"Next" in first and b"Event-10!" in first and b"Event-0!" not in first
    assert b"Event-0!" in client.get("/notifications?page=2").data


@pytest.mark.parametrize("path", ["/notifications/1/read", "/notifications/read-all"])
def test_read_requires_csrf(app, desk, path):
    raw = FlaskClient(app, response_wrapper=app.response_class)
    assert act(raw, desk[0]).post(path).status_code == 400


def test_notifications_require_login(client):
    assert client.get("/notifications").status_code == 302
    assert client.post("/notifications/read-all").status_code == 302


def test_dashboard_admin_only(client, desk):
    assert client.get("/admin/support").status_code == 302
    assert act(client, desk[0]).get("/admin/support").status_code == 403


def test_empty_dashboard(logged_in_client):
    page = logged_in_client.get("/admin/support")
    assert page.status_code == 200 and b"No data yet" in page.data


def test_dashboard_metrics(app, client, desk):
    now = utcnow()
    with app.app_context():
        for title, status, age, hours in [
                ("Old open", "Open", 4, None), ("Old pending", "In Progress", 3, None),
                ("Closed A", "Resolved", 5, 2), ("Closed B", "Resolved", 4, 5)]:
            start = now - timedelta(days=age)
            db.session.add(Ticket(user_id=desk[0], subject=title, message="Demo", category="Account",
                                  status=status, created_at=start,
                                  resolved_at=start + timedelta(hours=hours) if hours else None))
        db.session.commit()
    page = act(client, 1).get("/admin/support").data
    assert b"3h 30m" in page and b"Open<strong>3" in page
    assert b'category=Account' in page and b'value="4"' in page
    assert b"Old open" in page and b"Old pending" in page
    assert b"Closed A" not in page and b"Private subject" not in page
