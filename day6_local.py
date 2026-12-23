"""Local demonstration only: use a separate, persistent database of fictional records."""
import argparse
import os
from pathlib import Path
import secrets

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    # Never read or connect to the user's production database in this command.
    os.environ["DATABASE_URL"] = "sqlite:///day6_demo.db"
    from app import create_app
    from models import Student, Course, Enrolment, db
    from day6_migrate import migrate_database
    home = Path(__file__).resolve().parent / "instance"
    home.mkdir(exist_ok=True)
    secret = home / "day6-demo.secret"
    if not secret.exists():
        secret.write_text(secrets.token_hex(32), encoding="ascii")
    os.environ["SECRET_KEY"] = secret.read_text(encoding="ascii").strip()
    fresh = not (home / "day6_demo.db").exists()
    app = create_app()
    migrate_database(app)
    if fresh:
        with app.app_context():
            students = [Student(name=f"Demo Student {letter}", email=f"demo{letter.lower()}@example.com",
                                college="Demo College", branch=branch)
                        for letter, branch in zip("ABCDE", ["CSE", "IT", "ECE", "CSE", "IT"])]
            courses = [Course(title=title, description=description) for title, description in [
                ("Python Basics", "Programming fundamentals"),
                ("Web Development", "HTML, CSS and JavaScript"),
                ("PostgreSQL", "Relational databases and SQL"),
            ]]
            db.session.add_all(students + courses)
            db.session.flush()
            for s, c in [(0,0),(1,0),(2,0),(0,1),(3,1),(1,2),(4,2)]:
                db.session.add(Enrolment(student_id=students[s].id, course_id=courses[c].id))
            db.session.commit()
    print("Local demo ready (fictional records only). Day 5 database unchanged.", flush=True)
    if not args.prepare_only:
        print("Dashboard: http://127.0.0.1:5000/dashboard", flush=True)
        print("Register/login to manage courses. Ctrl+C stops the server.", flush=True)
        app.run(host="127.0.0.1", port=5000, debug=False)

if __name__ == "__main__":
    main()
