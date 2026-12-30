import pytest
from flask.testing import FlaskClient
from models import db, Ticket, User, AuditLog, TicketReply

DATA = dict(subject="Missing lab", category="Course", message="Private demo question")


@pytest.fixture
def readers(app):
    with app.app_context():
        a, b = [User(name=name, email=name + "@example.com", password_hash="!")
                for name in ("Alpha", "Beta")]
        db.session.add_all([a, b])
        db.session.commit()
        return a.id, b.id


def as_user(client, uid):
    with client.session_transaction() as s:
        s.clear()
        s["_user_id"] = str(uid)
    return client


def test_guest(client):
    for path in ("/tickets", "/tickets/new", "/tickets/1", "/admin/tickets"):
        assert client.get(path).status_code == 302


def test_forged_owner_status_ignored(app, client, readers):
    a, b = readers
    response = as_user(client, a).post("/tickets/new", data=dict(DATA, user_id=b, status="Resolved"))
    assert response.status_code == 302
    assert b"Missing lab" in client.get("/tickets").data
    with app.app_context():
        t = Ticket.query.one()
        assert t.user_id == a and t.status == "Open" and t.created_at and t.updated_at


def test_changing_url_cannot_read_another_ticket(client, readers):
    a, b = readers
    first = as_user(client, a).post("/tickets/new", data=DATA).location
    second = as_user(client, b).post("/tickets/new", data=dict(DATA, subject="Other issue")).location
    assert first != second and client.get(second).status_code == 200
    denied = client.get(first)
    assert denied.status_code == 404 and b"Private demo question" not in denied.data
    assert b"Missing lab" not in client.get("/tickets").data


def test_viewer_cannot_manage(client, readers):
    as_user(client, readers[0]).post("/tickets/new", data=DATA)
    assert client.get("/admin/tickets").status_code == 403
    assert client.post("/admin/tickets/1", data={"status": "Resolved"}).status_code == 403
    assert b"Open" in client.get("/tickets/1").data


@pytest.mark.parametrize("override", [dict(message=" "), dict(category="Unknown"),
                                       dict(subject="x"*151), dict(message="x"*4001)])
def test_invalid_ticket(app, client, readers, override):
    assert as_user(client, readers[0]).post("/tickets/new", data={**DATA, **override}).status_code == 400
    with app.app_context():
        assert Ticket.query.count() == AuditLog.query.count() == 0


def test_replies_audit_and_status(app, logged_in_client, readers):
    c = logged_in_client
    with c.session_transaction() as s:
        admin = int(s["_user_id"])
    as_user(c, readers[0]).post("/tickets/new", data=DATA)
    as_user(c, admin)
    assert b"Missing lab" in c.get("/admin/tickets").data
    assert c.post("/admin/tickets/1", data=dict(reply="Private response", status="In Progress")).status_code == 302
    assert c.post("/admin/tickets/1", data=dict(reply="Final response")).status_code == 302
    assert c.post("/admin/tickets/1", data=dict(status="Resolved")).status_code == 302
    logs = c.get("/api/audit-logs")
    assert b"Private" not in logs.data and b"Missing lab" not in logs.data
    with app.app_context():
        events = AuditLog.query.order_by(AuditLog.id).all()
        assert [e.action for e in events] == ["create","reply","status_change","reply","status_change"]
        assert all(e.record_type == "ticket" and e.record_id == 1 for e in events)
        assert events[0].user_id == readers[0] and events[1].user_id == admin
        assert Ticket.query.one().updated_at >= Ticket.query.one().created_at
    html = as_user(c, readers[0]).get("/tickets/1").data
    assert all(word in html for word in (b"Private response", b"Final response", b"Resolved"))


def test_pagination_filters(app, logged_in_client, readers):
    with app.app_context():
        for i in range(12):
            db.session.add(Ticket(user_id=readers[0], **dict(DATA, subject=f"Lesson {i}")))
        db.session.add(Ticket(user_id=readers[1], **dict(DATA, subject="Other status", status="Resolved")))
        db.session.add(Ticket(user_id=readers[1], **dict(DATA, subject="Other category", category="Other")))
        db.session.commit()
    c = logged_in_client
    url = "/admin/tickets?category=Course&status=Open"
    first = c.get(url).data
    assert first.count(b"Lesson ") == 10 and b"page=2" in first
    assert b"category=Course" in first and b"status=Open" in first
    second = c.get(url+"&page=2").data
    assert second.count(b"Lesson ") == 2 and b"Previous" in second
    assert b"Other category" not in first+second and b"Other status" not in first+second
    assert c.get("/admin/tickets?status=no").status_code == 400
    as_user(c, readers[0])
    assert c.get("/tickets?page=2").data.count(b"Lesson ") == 2


def test_invalid_update_is_atomic(app, logged_in_client):
    c = logged_in_client
    c.post("/tickets/new", data=DATA)
    for data in [dict(reply="hidden", status="Invalid"), dict(reply=" "), dict(reply="x"*4001)]:
        assert c.post("/admin/tickets/1", data=data).status_code == 400
    with app.app_context():
        assert TicketReply.query.count() == 0 and AuditLog.query.count() == 1


def test_csrf_enforced(app, user):
    raw = FlaskClient(app, response_wrapper=app.response_class)
    with raw.session_transaction() as s:
        s["_user_id"] = "1"
    assert raw.post("/tickets/new", data=DATA).status_code == 400
    assert raw.post("/admin/tickets/1", data=dict(reply="hello")).status_code == 400


def test_escaped_content(client, readers):
    c = as_user(client, readers[0])
    c.post("/tickets/new", data=dict(DATA, message="<script>demo</script>"))
    assert b"&lt;script&gt;demo" in c.get("/tickets/1").data
