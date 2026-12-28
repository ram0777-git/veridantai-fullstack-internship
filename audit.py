"""Write log rows in the same transaction as the corresponding change."""
from flask_login import current_user
from models import db, AuditLog, Student, Course, Enrolment


def record(action, kind, key=None):
    db.session.add(AuditLog(user_id=current_user.id, action=action,
                            record_type=kind, record_id=key))


def save_change(action, obj):
    if action == "delete":
        if isinstance(obj, (Student, Course)):
            # Lock the parent on PostgreSQL before enumerating cascaded deletes.
            db.session.refresh(obj, with_for_update=True)
            column = Enrolment.student_id if isinstance(obj, Student) else Enrolment.course_id
            ids = db.session.query(Enrolment.id).filter(column == obj.id).with_for_update().all()
            for (key,) in ids:
                record("delete", "enrolment", key)
        db.session.delete(obj)
    db.session.flush()
    record(action, type(obj).__name__.lower(), obj.id)
    db.session.commit()
