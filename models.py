from datetime import datetime, timezone
from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


def utcnow():
    return datetime.now(timezone.utc)


class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True)
    college = db.Column(db.String(150), nullable=False)
    branch = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "college": self.college,
            "branch": self.branch,
            "created_at": self.created_at.isoformat(),
        }


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="viewer", server_default="viewer")

    @property
    def is_admin(self):
        return self.role == "admin"

    created_at = db.Column(db.DateTime, default=utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Course(db.Model):
    __tablename__ = "courses"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.String(500), nullable=False, default="")

    def to_dict(self):
        return {"id": self.id, "title": self.title, "description": self.description}


class Enrolment(db.Model):
    __tablename__ = "enrolments"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id", ondelete="CASCADE"),
                           nullable=False, index=True)
    course_id = db.Column(db.Integer, db.ForeignKey("courses.id", ondelete="CASCADE"),
                          nullable=False, index=True)
    enrolled_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    __table_args__ = (db.UniqueConstraint("student_id", "course_id", name="uq_student_course"),)

    student = db.relationship("Student", backref=db.backref(
        "enrolments", cascade="all, delete-orphan", passive_deletes=True))
    course = db.relationship("Course", backref=db.backref(
        "enrolments", cascade="all, delete-orphan", passive_deletes=True))

    def to_dict(self):
        return {"id": self.id, "student_id": self.student_id, "course_id": self.course_id,
                "enrolled_at": self.enrolled_at.isoformat()}


class AuditLog(db.Model):
    __tablename__ = "audit_logs"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    action = db.Column(db.String(16), nullable=False)
    record_type = db.Column(db.String(32), nullable=False)
    record_id = db.Column(db.Integer)  # A CSV export covers the whole collection.
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    def to_dict(self):
        return dict(id=self.id, user_id=self.user_id, action=self.action,
                    record_type=self.record_type, record_id=self.record_id,
                    created_at=self.created_at.replace(tzinfo=timezone.utc).isoformat())


class LoginWindow(db.Model):
    __tablename__ = "login_windows"
    email_key = db.Column(db.String(64), primary_key=True)
    failures = db.Column(db.JSON, nullable=False)
    blocked_until = db.Column(db.Float, nullable=False)


class Ticket(db.Model):
    resolved_at = db.Column(db.DateTime(timezone=True))
    __tablename__ = "tickets"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    subject = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(32), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Open", server_default="Open")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)
    __table_args__ = (db.CheckConstraint(
        "status IN ('Open','In Progress','Resolved')", name="ck_ticket_status"),)
    owner = db.relationship("User")
    replies = db.relationship("TicketReply", order_by="TicketReply.id", back_populates="ticket")


class TicketReply(db.Model):
    __tablename__ = "ticket_replies"
    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey("tickets.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    ticket = db.relationship("Ticket", back_populates="replies")
    author = db.relationship("User")


class Notification(db.Model):
    __tablename__ = "notifications"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    ticket_id = db.Column(db.Integer, db.ForeignKey("tickets.id"), nullable=False)
    text = db.Column(db.String(160), nullable=False)
    is_read = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    __table_args__ = (db.Index("ix_notice_owner_time", "user_id", "created_at", "id"),
                      db.Index("ix_notice_owner_read", "user_id", "is_read"))
