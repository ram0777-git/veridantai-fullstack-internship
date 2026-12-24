import pytest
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
