import re
from flask.testing import FlaskClient
import pytest


class BrowserClient(FlaskClient):
    """Give existing functional tests the same CSRF header as the browser."""
    def open(self, *args, **kwargs):
        if kwargs.get("method") in {"POST", "PUT", "PATCH", "DELETE"}:
            page = super().open("/", method="GET")
            token = re.search(rb'name="csrf-token" content="([^"]+)"', page.data)[1]
            kwargs.setdefault("headers", {}).setdefault("X-CSRFToken", token.decode())
        return super().open(*args, **kwargs)

from app import create_app
from models import db, User


@pytest.fixture
def app():
    # A separate in-memory test database: students.db is never touched.
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "SECRET_KEY": "test-secret-key",
    })
    with app.app_context():
        db.create_all()
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    app.test_client_class = BrowserClient
    return app.test_client()


@pytest.fixture
def user(app):
    with app.app_context():
        new_user = User(name="Test User", email="test@example.com", role="admin")
        new_user.set_password("secret123")
        db.session.add(new_user)
        db.session.commit()


@pytest.fixture
def logged_in_client(client, user):
    client.post("/login", data={"email": "test@example.com", "password": "secret123"})
    return client
