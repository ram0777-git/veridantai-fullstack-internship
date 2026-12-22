from pathlib import Path

from app import create_app, database_url
from test_app import VALID_STUDENT


def test_app_uses_database_url_when_set(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    app = create_app({"TESTING": True})
    assert app.config["SQLALCHEMY_DATABASE_URI"] == "sqlite://"


def test_postgres_prefix_is_fixed_and_sqlite_is_the_fallback(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgres://user:pw@host/db")
    assert database_url() == "postgresql+psycopg2://user:pw@host/db"
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pw@host/db?sslmode=require")
    assert database_url() == "postgresql+psycopg2://user:pw@host/db?sslmode=require"
    monkeypatch.delenv("DATABASE_URL")
    assert database_url() == "sqlite:///students.db"


def test_live_page_loads(client):
    response = client.get("/students/live")
    assert response.status_code == 200
    assert b'id="live"' in response.data


def test_live_page_hides_edit_controls_when_logged_out(client):
    assert b"student-form" not in client.get("/students/live").data


def test_live_page_shows_edit_controls_when_logged_in(logged_in_client):
    assert b"student-form" in logged_in_client.get("/students/live").data


def test_api_still_rejects_changes_when_logged_out(client):
    assert client.put("/api/students/1", json=VALID_STUDENT).status_code == 401
    assert client.delete("/api/students/1").status_code == 401


def test_javascript_never_uses_innerhtml():
    for name in ("live.js", "script.js"):
        source = (Path(__file__).parent.parent / "static" / name).read_text(encoding="utf-8")
        assert "innerHTML" not in source and "insertAdjacentHTML" not in source
