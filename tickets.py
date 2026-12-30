"""Authenticated student support. Ownership is always taken from the session."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from audit import record
from models import db, Ticket
from routes import positive_arg

bp = Blueprint("tickets", __name__)
CATEGORIES = ("Enrolment", "Course", "Account", "Technical", "Other")
STATUSES = ("Open", "In Progress", "Resolved")


def page_of(query):
    return query.order_by(Ticket.updated_at.desc(), Ticket.id.desc()).paginate(
        page=positive_arg("page", 1), per_page=10, error_out=False)


def field(name):
    value = request.form.get(name, "").strip()
    if "\x00" in value:
        abort(400)
    return value


@bp.get("/tickets")
@login_required
def mine():
    page = page_of(Ticket.query.filter_by(user_id=current_user.id))
    return render_template("ticket_list.html", page=page, admin=False)


@bp.route("/tickets/new", methods=["GET", "POST"])
@login_required
def new():
    if request.method == "GET":
        return render_template("ticket_new.html", categories=CATEGORIES)
    subject, category, message = map(field, ("subject", "category", "message"))
    if not (1 <= len(subject) <= 150 and category in CATEGORIES and 1 <= len(message) <= 4000):
        flash("Enter a subject, choose a category and include a message within the limits.", "error")
        return render_template("ticket_new.html", categories=CATEGORIES), 400
    ticket = Ticket(user_id=current_user.id, subject=subject, category=category, message=message)
    db.session.add(ticket)
    db.session.flush()
    record("create", "ticket", ticket.id)
    db.session.commit()
    flash("Ticket submitted.", "success")
    return redirect(url_for("tickets.detail", ticket_id=ticket.id))


@bp.get("/tickets/<int:ticket_id>")
@login_required
def detail(ticket_id):
    query = Ticket.query.filter_by(id=ticket_id)
    if not current_user.is_admin:
        query = query.filter_by(user_id=current_user.id)
    return render_template("ticket_detail.html", ticket=query.first_or_404(), statuses=STATUSES)
