"""Local only. Create a fresh throwaway demo in memory with fictional records."""
import os
import secrets

if __name__ == "__main__":
    os.environ["DATABASE_URL"] = "sqlite://"
    os.environ["SECRET_KEY"] = secrets.token_hex(32)
    from app import create_app
    from models import db, Student, User, Course
    from day6_migrate import migrate_database

    app = create_app()
    migrate_database(app)
    with app.app_context():
        password = secrets.token_urlsafe(12)
        for role in ("admin", "viewer"):
            u = User(name="Demo " + role.title(), role=role, email=role+"@example.com")
            u.set_password(password)
            db.session.add(u)
        db.session.add(Student(name="Demo One", email="one@example.com",
                               college="Example College", branch="CSE"))
        db.session.add(Course(title="Demo Python"))
        db.session.commit()
    print("LOCAL ONLY. Data resets on restart. Keep this password out of screenshots.")
    print("admin@example.com or viewer@example.com | temporary password", password, flush=True)
    print("Open http://127.0.0.1:5000/login")
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=False)
