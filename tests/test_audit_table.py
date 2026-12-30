from models import User, db


def test_audit_html_and_json(logged_in_client):
    c = logged_in_client
    for _ in range(11):
        c.get("/api/students/export")
    first = c.get("/admin/audit-logs")
    assert first.status_code == 200 and first.data.count(b"<td>export</td>") == 10
    assert b"Next" in first.data
    assert c.get("/admin/audit-logs?page=2").data.count(b"<td>export</td>") == 1
    assert c.get("/api/audit-logs").json["total"] == 11


def test_audit_table_private(app, client):
    assert client.get("/admin/audit-logs").status_code == 302
    with app.app_context():
        reader = User(name="Reader", email="reader@example.com", password_hash="!")
        db.session.add(reader)
        db.session.commit()
        uid = str(reader.id)
    with client.session_transaction() as session:
        session["_user_id"] = uid
    assert client.get("/admin/audit-logs").status_code == 403
