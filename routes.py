import re
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, abort
from sqlalchemy import or_
from flask_login import login_required, current_user
from models import db, Student
from validators import validate_student

bp = Blueprint("main", __name__)
PER_PAGE = 10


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
    page = request.args.get("page", 1, type=int)
    query = Student.query
    if q:
        query = query.filter(Student.name.ilike(f"%{q}%"))
    pagination = query.order_by(Student.id).paginate(page=page, per_page=PER_PAGE, error_out=False)
    return render_template("students.html", students=pagination.items, pagination=pagination, q=q)


@bp.route("/students/live")
def live_students():
    return render_template("live.html")


@bp.route("/students/add", methods=["GET", "POST"])
@login_required
def add_student():
    if request.method == "POST":
        values, errors = validate_student(request.form)
        if not errors:
            db.session.add(Student(**values))
            db.session.commit()
            flash("Student added successfully.", "success")
            return redirect(url_for("main.list_students"))
        return render_template("form.html", form=request.form, errors=errors, student=None)
    return render_template("form.html", form={}, errors=[], student=None)


@bp.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
@login_required
def edit_student(student_id):
    student = db.get_or_404(Student, student_id)
    if request.method == "POST":
        values, errors = validate_student(request.form, student.id)
        if not errors:
            for key, value in values.items():
                setattr(student, key, value)
            db.session.commit()
            flash("Student updated successfully.", "success")
            return redirect(url_for("main.list_students"))
        return render_template("form.html", form=request.form, errors=errors, student=student)
    return render_template("form.html", form=student.to_dict(), errors=[], student=student)


@bp.route("/students/<int:student_id>/delete", methods=["POST"])
@login_required
def delete_student(student_id):
    student = db.get_or_404(Student, student_id)
    db.session.delete(student)
    db.session.commit()
    flash("Student deleted.", "success")
    return redirect(url_for("main.list_students"))


API_ID = "/api/students/<int(max=9223372036854775807):student_id>"


def positive_arg(name, default):
    raw = request.args.get(name, str(default))
    if not re.fullmatch(r"[0-9]{1,9}", raw) or int(raw) < 1:
        abort(400, f"{name} must be a positive integer.")
    return int(raw)


@bp.route("/api/students", methods=["GET", "POST"])
def api_students():
    if request.method == "POST":
        if not current_user.is_authenticated:
            return jsonify({"error": "Authentication required."}), 401
        values, errors = validate_student(request.get_json(silent=True))
        if errors:
            return jsonify({"error": " ".join(errors)}), 400
        student = Student(**values)
        db.session.add(student)
        db.session.commit()
        return jsonify(student.to_dict()), 201
    page = positive_arg("page", 1)
    per_page = min(positive_arg("per_page", PER_PAGE), 50)
    search = request.args.get("search", "").strip()
    query = Student.query
    if search:
        columns = (Student.name, Student.email, Student.college, Student.branch)
        query = query.filter(or_(*(c.icontains(search, autoescape=True) for c in columns)))
    result = query.order_by(Student.id).paginate(
        page=page, per_page=per_page, error_out=False)
    return jsonify({"items": [s.to_dict() for s in result.items], "page": page,
                    "total": result.total, "pages": result.pages})


@bp.route(API_ID)
def api_get_student(student_id):
    return jsonify(db.get_or_404(Student, student_id).to_dict())


@bp.route(API_ID, methods=["PUT"])
@login_required
def api_update_student(student_id):
    student = db.get_or_404(Student, student_id)
    values, errors = validate_student(request.get_json(silent=True), student.id)
    if errors:
        return jsonify({"error": " ".join(errors)}), 400
    for key, value in values.items():
        setattr(student, key, value)
    db.session.commit()
    return jsonify(student.to_dict())


@bp.route(API_ID, methods=["DELETE"])
@login_required
def api_delete_student(student_id):
    db.session.delete(db.get_or_404(Student, student_id))
    db.session.commit()
    return "", 204


@bp.app_errorhandler(404)
def not_found(error):
    if request.path.startswith("/api/"):
        return jsonify({"error": "Not found."}), 404
    return render_template("404.html"), 404
