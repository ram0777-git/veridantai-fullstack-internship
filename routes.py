import re
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from models import db, Student

bp = Blueprint("main", __name__)
FIELDS = ("name", "email", "college", "branch")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def clean(data):
    return {f: (data.get(f) or "").strip() for f in FIELDS}


def validate(data, student_id=None):
    errors = []
    values = clean(data)
    for field, value in values.items():
        if not value:
            errors.append(f"{field.capitalize()} is required.")
    email = values["email"]
    if email and not EMAIL_RE.match(email):
        errors.append("Please enter a valid email address.")
    elif email:
        existing = Student.query.filter_by(email=email).first()
        if existing and existing.id != student_id:
            errors.append("This email is already registered.")
    return errors


@bp.route("/")
def home():
    return render_template("index.html")


@bp.route("/api/profile")
def profile():
    return jsonify({
        "name": "Ramanugula Rama Sai Durga",
        "college": "Raghu Engineering College",
        "skills": ["HTML", "CSS", "Python", "JavaScript"]
    })


@bp.route("/students")
def list_students():
    q = request.args.get("q", "").strip()
    query = Student.query
    if q:
        query = query.filter(Student.name.ilike(f"%{q}%"))
    students = query.order_by(Student.id).all()
    return render_template("students.html", students=students, q=q)


@bp.route("/students/add", methods=["GET", "POST"])
def add_student():
    if request.method == "POST":
        errors = validate(request.form)
        if not errors:
            db.session.add(Student(**clean(request.form)))
            db.session.commit()
            flash("Student added successfully.", "success")
            return redirect(url_for("main.list_students"))
        return render_template("form.html", form=request.form, errors=errors, student=None)
    return render_template("form.html", form={}, errors=[], student=None)


@bp.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
def edit_student(student_id):
    student = db.get_or_404(Student, student_id)
    if request.method == "POST":
        errors = validate(request.form, student.id)
        if not errors:
            for key, value in clean(request.form).items():
                setattr(student, key, value)
            db.session.commit()
            flash("Student updated successfully.", "success")
            return redirect(url_for("main.list_students"))
        return render_template("form.html", form=request.form, errors=errors, student=student)
    return render_template("form.html", form=student.to_dict(), errors=[], student=student)


@bp.route("/students/<int:student_id>/delete", methods=["POST"])
def delete_student(student_id):
    student = db.get_or_404(Student, student_id)
    db.session.delete(student)
    db.session.commit()
    flash("Student deleted.", "success")
    return redirect(url_for("main.list_students"))


@bp.route("/api/students", methods=["GET", "POST"])
def api_students():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        errors = validate(data)
        if errors:
            return jsonify({"errors": errors}), 400
        student = Student(**clean(data))
        db.session.add(student)
        db.session.commit()
        return jsonify(student.to_dict()), 201
    students = Student.query.order_by(Student.id).all()
    return jsonify([s.to_dict() for s in students])
