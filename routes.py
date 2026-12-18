from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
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


@bp.route("/api/students", methods=["GET", "POST"])
def api_students():
    if request.method == "POST":
        if not current_user.is_authenticated:
            return jsonify({"error": "Authentication required."}), 401
        values, errors = validate_student(request.get_json(silent=True))
        if errors:
            return jsonify({"errors": errors}), 400
        student = Student(**values)
        db.session.add(student)
        db.session.commit()
        return jsonify(student.to_dict()), 201
    students = Student.query.order_by(Student.id).all()
    return jsonify([s.to_dict() for s in students])


@bp.app_errorhandler(404)
def not_found(error):
    if request.path.startswith("/api/"):
        return jsonify({"error": "Not found."}), 404
    return render_template("404.html"), 404
