"""Upgrade a fresh database or adopt the verified, unversioned Day 5 schema."""
import os
from alembic.runtime.migration import MigrationContext
from flask_migrate import stamp, upgrade
from sqlalchemy import inspect, text
from app import create_app
from models import db, Student, User

BASELINE = "day5_baseline"
HEAD = "day10_notifications"
OLD = {"student", "users"}
NEW = {"courses", "enrolments", "audit_logs", "login_windows", "tickets", "ticket_replies", "notifications"}


def check_legacy(connection):
    inspector = inspect(connection)
    for table in (Student.__table__, User.__table__):
        name = table.name
        columns = {c["name"]: c for c in inspector.get_columns(name)}
        expected = set(table.columns.keys()) - ({"role"} if name == "users" else set())
        if set(columns) != expected:
            raise RuntimeError(f"Unexpected {name} columns; refusing to stamp.")
        for model_col in table.columns:
            if name == "users" and model_col.name == "role":
                continue
            actual = columns[model_col.name]
            expected_type = model_col.type.compile(dialect=connection.dialect).upper()
            actual_type = actual["type"].compile(dialect=connection.dialect).upper()
            if actual_type != expected_type or actual["nullable"] != model_col.nullable:
                raise RuntimeError(f"Unexpected {name}.{model_col.name} schema; refusing to stamp.")
        if inspector.get_pk_constraint(name)["constrained_columns"] != ["id"]:
            raise RuntimeError(f"Unexpected {name} primary key; refusing to stamp.")
        unique = {tuple(c["column_names"]) for c in inspector.get_unique_constraints(name)}
        unique.update(tuple(i["column_names"]) for i in inspector.get_indexes(name) if i["unique"])
        if ("email",) not in unique:
            raise RuntimeError(f"Missing unique email constraint on {name}; refusing to stamp.")


def migrate_database(app):
    with app.app_context():
        # A PostgreSQL transaction lock serializes upgrades and also works with transaction poolers.
        with db.engine.connect() as connection:
            postgres = connection.dialect.name == "postgresql"
            if postgres:
                connection.execute(text("SELECT pg_advisory_xact_lock(76420606)"))
            try:
                tables = set(inspect(connection).get_table_names())
                versions = MigrationContext.configure(connection).get_current_heads()
                if not versions:
                    if tables & NEW:
                        raise RuntimeError("Unversioned Day 6 tables already exist; manual review needed.")
                    if OLD.issubset(tables):
                        check_legacy(connection)
                        stamp(revision=BASELINE)
                    elif tables - {"alembic_version"}:
                        raise RuntimeError("Unknown or incomplete database schema; refusing to upgrade.")
                elif versions not in [(BASELINE,), ("day6_courses",), ("day7_roles",), ("day8_audit",), ("day8_login",), ("day9_tickets",), (HEAD,)]:
                    raise RuntimeError("Unknown migration revision; refusing to change the database.")
                upgrade()
                with db.engine.connect() as verification:
                    current = MigrationContext.configure(verification).get_current_heads()
                    if current != (HEAD,) or not OLD.union(NEW).issubset(inspect(verification).get_table_names()):
                        raise RuntimeError("Migration verification failed.")
                print("Database migration verified: day10_notifications", flush=True)
            finally:
                if postgres:
                    connection.rollback()


if __name__ == "__main__":
    # Fail closed on deployment if persistent connection is missing.
    if os.environ.get("RENDER") == "true" and not os.environ.get("DATABASE_URL"):
        raise SystemExit("DATABASE_URL is required on Render.")
    migrate_database(create_app())
