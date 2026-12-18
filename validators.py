import re
from sqlalchemy import func
from models import Student

FIELDS = ("name", "email", "college", "branch")
MAX_LEN = {"name": 100, "email": 120, "college": 150, "branch": 100}
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_student(data, student_id=None):
    """Check form or JSON input. Returns (clean_values, error_messages)."""
    if not isinstance(data, dict):
        return {}, ["Request body must be a JSON object."]

    values, errors = {}, []
    for field in FIELDS:
        label = field.capitalize()
        raw = data.get(field)
        if raw is None:
            errors.append(f"{label} is required.")
        elif not isinstance(raw, str):
            errors.append(f"{label} must be text.")
        elif not raw.strip():
            errors.append(f"{label} is required.")
        elif len(raw.strip()) > MAX_LEN[field]:
            errors.append(f"{label} must be at most {MAX_LEN[field]} characters.")
        else:
            values[field] = raw.strip()

    email = values.get("email")
    if email:
        if not EMAIL_RE.match(email):
            errors.append("Please enter a valid email address.")
        else:
            values["email"] = email.lower()
            existing = Student.query.filter(func.lower(Student.email) == email.lower()).first()
            if existing and existing.id != student_id:
                errors.append("This email is already registered.")
    return values, errors
