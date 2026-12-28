"""Serialize attempts per normalized email, including unregistered addresses."""
import hashlib
from time import time
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from models import db, LoginWindow, User

WINDOW = 15 * 60


def check_login(email, password):
    key = hashlib.sha256(email.strip().lower().encode()).hexdigest()
    insert = pg_insert if db.engine.dialect.name == "postgresql" else sqlite_insert
    # The insert takes the SQLite write lock. PostgreSQL uses the row lock below.
    db.session.execute(insert(LoginWindow).values(
        email_key=key, failures=[], blocked_until=0
    ).on_conflict_do_nothing(index_elements=["email_key"]))
    window = db.session.get(LoginWindow, key, with_for_update=True)
    now = time()
    if window.blocked_until > now:
        db.session.rollback()
        return None, True
    user = User.query.filter(func.lower(User.email) == email).first()
    if user and user.check_password(password):
        window.failures = []
        window.blocked_until = 0
        db.session.commit()
        return user, False
    failures = [t for t in window.failures if t > now - WINDOW] + [now]
    blocked = len(failures) >= 5
    window.blocked_until = now + WINDOW if blocked else 0
    window.failures = [] if blocked else failures
    db.session.commit()
    return None, blocked
