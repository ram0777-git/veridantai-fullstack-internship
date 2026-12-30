from audit import record, save_change
from models import AuditLog
import csv
import io
from flask import Response
from functools import wraps
import re
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, abort
from sqlalchemy import or_, func
from sqlalchemy.exc import IntegrityError
from flask_login import login_required, current_user
from models import db, Student, Course, Enrolment
from validators import validate_student

bp = Blueprint("main", __name__)
PER_PAGE = 10

def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not current_user.is_admin:
            return jsonify({"error": "Admin access required."}), 403
        return view(*args, **kwargs)
    return wrapped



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



def filter_students(query):
    branch = request.args.get("branch", "").strip()
    course = request.args.get("course", "").strip()

    if branch:
        query = query.filter(
            Student.branch.icontains(branch, autoescape=True)
        )

    if course:
        query = query.filter(
            Student.enrolments.any(
                Enrolment.course.has(
                    Course.title.icontains(course, autoescape=True)
                )
            )
        )

    return query


@bp.route("/students")
def list_students():
    q = request.args.get("q", "").strip()
    page = request.args.get("page", 1, type=int)
    query = filter_students(Student.query)
    if q:
        query = query.filter(Student.name.ilike(f"%{q}%"))
    pagination = query.order_by(Student.id).paginate(page=page, per_page=PER_PAGE, error_out=False)
    return render_template("students.html", students=pagination.items, pagination=pagination, q=q)


@bp.route("/students/live")
def live_students():
    return render_template("live.html")


@bp.route("/students/add", methods=["GET", "POST"])
@admin_required
def add_student():
    if request.method == "POST":
        values, errors = validate_student(request.form)
        if not errors:
            student = Student(**values)
            db.session.add(student)
            save_change("create", student)
            flash("Student added successfully.", "success")
            return redirect(url_for("main.list_students"))
        return render_template("form.html", form=request.form, errors=errors, student=None)
    return render_template("form.html", form={}, errors=[], student=None)


@bp.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_student(student_id):
    student = db.get_or_404(Student, student_id)
    if request.method == "POST":
        values, errors = validate_student(request.form, student.id)
        if not errors:
            for key, value in values.items():
                setattr(student, key, value)
            save_change("update", student)
            flash("Student updated successfully.", "success")
            return redirect(url_for("main.list_students"))
        return render_template("form.html", form=request.form, errors=errors, student=student)
    return render_template("form.html", form=student.to_dict(), errors=[], student=student)


@bp.route("/students/<int:student_id>/delete", methods=["POST"])
@admin_required
def delete_student(student_id):
    student = db.get_or_404(Student, student_id)
    save_change("delete", student)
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
        if not current_user.is_admin:
            return jsonify({"error": "Admin access required."}), 403
        values, errors = validate_student(request.get_json(silent=True))
        if errors:
            return jsonify({"error": " ".join(errors)}), 400
        student = Student(**values)
        db.session.add(student)
        save_change("create", student)
        return jsonify(student.to_dict()), 201
    page = positive_arg("page", 1)
    per_page = min(positive_arg("per_page", PER_PAGE), 50)
    search = request.args.get("search", "").strip()
    query = filter_students(Student.query)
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
@admin_required
def api_update_student(student_id):
    student = db.get_or_404(Student, student_id)
    values, errors = validate_student(request.get_json(silent=True), student.id)
    if errors:
        return jsonify({"error": " ".join(errors)}), 400
    for key, value in values.items():
        setattr(student, key, value)
    save_change("update", student)
    return jsonify(student.to_dict())


@bp.route(API_ID, methods=["DELETE"])
@admin_required
def api_delete_student(student_id):
    student = db.get_or_404(Student, student_id)
    save_change("delete", student)
    return "", 204


@bp.app_errorhandler(404)
def not_found(error):
    if request.path.startswith("/api/"):
        return jsonify({"error": "Not found."}), 404
    return render_template("404.html"), 404


# Day 6: related tables and dashboard.
COURSE_ROUTE = "/api/courses/<int(min=1,max=2147483647):course_id>"
ENROLMENT_ROUTE = "/api/enrolments/<int(min=1,max=2147483647):enrolment_id>"


@bp.route("/api/courses", methods=["GET"])
def list_courses():
    search = request.args.get("search", request.args.get("name", "")).strip()
    query = Course.query

    if search:
        query = query.filter(
            Course.title.icontains(search, autoescape=True)
        )

    query = query.order_by(Course.id)

    if any(key in request.args for key in ("page", "per_page", "search", "name")):
        page = positive_arg("page", 1)
        per_page = min(positive_arg("per_page", PER_PAGE), 50)
        result = query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )

        return jsonify({
            "items": [c.to_dict() for c in result.items],
            "page": page,
            "total": result.total,
            "pages": result.pages
        })

    return jsonify([c.to_dict() for c in query])



@bp.route("/api/courses", methods=["POST"])
@admin_required
def create_course():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, "Expected a JSON object.")
    title = data.get("title")
    description = data.get("description", "")
    if not isinstance(title, str) or not title.strip() or len(title.strip()) > 150 or "\x00" in title:
        abort(400, "Course title must contain 1 to 150 characters.")
    if not isinstance(description, str) or len(description) > 500 or "\x00" in description:
        abort(400, "Description must be text with at most 500 characters.")
    course = Course(title=title.strip(), description=description.strip())
    db.session.add(course)
    save_change("create", course)
    return jsonify(course.to_dict()), 201


@bp.route(COURSE_ROUTE, methods=["DELETE"])
@admin_required
def delete_course(course_id):
    course = db.get_or_404(Course, course_id)
    save_change("delete", course)
    return "", 204


@bp.route("/api/enrolments", methods=["POST"])
@admin_required
def create_enrolment():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, "Expected a JSON object.")
    student_id, course_id = data.get("student_id"), data.get("course_id")
    if any(type(i) is not int or not 1 <= i <= 2147483647 for i in (student_id, course_id)):
        abort(400, "student_id and course_id must be positive integer IDs.")
    db.get_or_404(Student, student_id)
    db.get_or_404(Course, course_id)
    enrolment = Enrolment(student_id=student_id, course_id=course_id)
    db.session.add(enrolment)
    try:
        save_change("create", enrolment)
    except IntegrityError:
        db.session.rollback()
        if Enrolment.query.filter_by(student_id=student_id, course_id=course_id).first():
            abort(409, "Student is already enrolled in this course.")
        if db.session.get(Student, student_id) is None or db.session.get(Course, course_id) is None:
            abort(404, "Student or course no longer exists.")
        raise
    return jsonify(enrolment.to_dict()), 201


@bp.route(ENROLMENT_ROUTE, methods=["DELETE"])
@admin_required
def remove_enrolment(enrolment_id):
    enrolment = db.get_or_404(Enrolment, enrolment_id)
    save_change("delete", enrolment)
    return "", 204


@bp.route("/api/students/<int(min=1,max=2147483647):student_id>/courses")
def student_courses(student_id):
    db.get_or_404(Student, student_id)
    rows = db.session.query(Course, Enrolment.id).join(
        Enrolment, Course.id == Enrolment.course_id
    ).filter(Enrolment.student_id == student_id).order_by(Course.id).all()
    return jsonify([dict(course.to_dict(), enrolment_id=enrolment_id)
                    for course, enrolment_id in rows])


@bp.route("/api/dashboard")
def dashboard_api():
    rows = db.session.query(Course.id, Course.title, func.count(Enrolment.id)).outerjoin(
        Enrolment, Course.id == Enrolment.course_id
    ).group_by(Course.id, Course.title).order_by(Course.id).all()
    return jsonify({
        "total_students": Student.query.count(),
        "total_courses": Course.query.count(),
        "total_enrolments": Enrolment.query.count(),
        "enrolments_per_course": [
            {"course_id": course_id, "title": title, "count": count} for course_id, title, count in rows
        ],
    })


@bp.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")


# Day 7: Secure CSV export.

def safe_csv_cell(value):
    value = "" if value is None else str(value)

    if value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(
        ("=", "+", "-", "@")
    ):
        return "'" + value

    return value


@bp.route("/api/students/export")
@admin_required
def export_students():
    output = io.StringIO(newline="")
    writer = csv.writer(output, quoting=csv.QUOTE_ALL)

    writer.writerow([
        "ID", "Name", "Email", "College", "Branch", "Courses"
    ])

    students = Student.query.order_by(Student.id).all()

    for student in students:
        courses = ", ".join(sorted(
            enrolment.course.title
            for enrolment in student.enrolments
        ))

        writer.writerow([
            safe_csv_cell(value)
            for value in [
                student.id,
                student.name,
                student.email,
                student.college,
                student.branch,
                courses
            ]
        ])

    record("export", "student")
    db.session.commit()
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=students.csv",
            "Cache-Control": "no-store"
        }
    )


@bp.get("/api/audit-logs")
@admin_required
def audit_logs():
    page = positive_arg("page", 1)
    size = min(positive_arg("per_page", PER_PAGE), 50)
    logs = AuditLog.query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).paginate(
        page=page, per_page=size, error_out=False)
    return jsonify(items=[row.to_dict() for row in logs.items], page=page,
                   per_page=size, total=logs.total, pages=logs.pages)


@bp.get("/admin/audit-logs")
@admin_required
def audit_table():
    events = AuditLog.query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).paginate(
        page=positive_arg("page", 1), per_page=PER_PAGE, error_out=False)
    return render_template("audit_table.html", events=events)
