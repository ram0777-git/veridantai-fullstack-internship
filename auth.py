from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from sqlalchemy import func
from login_guard import check_login
from models import db, User
from validators import EMAIL_RE

bp = Blueprint("auth", __name__)


def is_safe_next(target):
    return bool(target) and target.startswith("/") and not target.startswith("//") and "\\" not in target


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.list_students"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        errors = []
        if not name:
            errors.append("Name is required.")
        elif len(name) > 100:
            errors.append("Name must be at most 100 characters.")
        if not email:
            errors.append("Email is required.")
        elif not EMAIL_RE.match(email):
            errors.append("Please enter a valid email address.")
        elif User.query.filter(func.lower(User.email) == email).first():
            errors.append("This email is already registered.")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters.")
        elif password != confirm:
            errors.append("Passwords do not match.")
        if not errors:
            user = User(name=name, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash("Account created. Please log in.", "success")
            return redirect(url_for("auth.login"))
        return render_template("register.html", form=request.form, errors=errors)
    return render_template("register.html", form={}, errors=[])


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.list_students"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user, blocked = check_login(email, password)
        if blocked:
            return render_template("login.html", form={"email": email}, errors=[
                "Login blocked for 15 minutes after five failed attempts. Try again later."
            ]), 429
        if user:
            login_user(user)
            flash(f"Welcome, {user.name}!", "success")
            target = request.args.get("next")
            return redirect(target if is_safe_next(target) else url_for("main.list_students"))
        return render_template("login.html", form=request.form, errors=["Invalid email or password."])
    return render_template("login.html", form={}, errors=[])


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))
