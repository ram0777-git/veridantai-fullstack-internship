"""Authenticated student support. Ownership is always taken from the session."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from audit import record
from models import db, Ticket, TicketReply, utcnow
from routes import admin_required, positive_arg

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


@bp.get("/admin/tickets")
@admin_required
def queue():
    status = request.args.get("status", "")
    category = request.args.get("category", "")
    if (status and status not in STATUSES) or (category and category not in CATEGORIES):
        abort(400)
    query = Ticket.query.options(db.joinedload(Ticket.owner))
    if status:
        query = query.filter_by(status=status)
    if category:
        query = query.filter_by(category=category)
    return render_template("ticket_list.html", page=page_of(query), admin=True,
                           statuses=STATUSES, categories=CATEGORIES, status=status, category=category)


@bp.post("/admin/tickets/<int:ticket_id>")
@admin_required
def respond(ticket_id):
    ticket = Ticket.query.filter_by(id=ticket_id).with_for_update().first_or_404()
    status = field("status") if "status" in request.form else ticket.status
    reply = field("reply")
    if status not in STATUSES or len(reply) > 4000:
        abort(400, "Choose a valid status and limit your reply to 4000 characters.")
    if not reply and ticket.status == status:
        flash("Enter a reply or change the status.", "error")
        return render_template("ticket_detail.html", ticket=ticket, statuses=STATUSES), 400
    if reply:
        db.session.add(TicketReply(ticket_id=ticket.id, user_id=current_user.id, body=reply))
        record("reply", "ticket", ticket.id)
    if ticket.status != status:
        ticket.status = status
        record("status_change", "ticket", ticket.id)
    ticket.updated_at = utcnow()
    db.session.commit()
    flash("Ticket updated.", "success")
    return redirect(url_for("tickets.detail", ticket_id=ticket.id))
