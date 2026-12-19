import csv
import io
from collections import Counter
from datetime import date, datetime

from flask import (Blueprint, Response, abort, flash, jsonify, redirect,
                   render_template, request, url_for)
from flask_login import current_user, login_required

from . import db
from .models import STATUSES, Application

bp = Blueprint("main", __name__)


def _own_or_404(app_id):
    item = db.session.get(Application, app_id)
    if item is None or item.user_id != current_user.id:
        abort(404)
    return item


def _parse_form(item):
    company = request.form.get("company", "").strip()
    role = request.form.get("role", "").strip()
    status = request.form.get("status", "Applied")
    if not company or not role:
        return "Company and role are required."
    if status not in STATUSES:
        return "Invalid status."
    salary = request.form.get("salary", "").strip()
    if salary and not salary.isdigit():
        return "Salary must be a whole number."
    applied = request.form.get("applied_on", "").strip()
    try:
        applied_on = datetime.strptime(applied, "%Y-%m-%d").date() if applied else date.today()
    except ValueError:
        return "Date must be YYYY-MM-DD."
    item.company, item.role, item.status = company, role, status
    item.location = request.form.get("location", "").strip() or None
    item.salary = int(salary) if salary else None
    item.url = request.form.get("url", "").strip() or None
    item.notes = request.form.get("notes", "").strip() or None
    item.applied_on = applied_on
    return None


def compute_stats(user):
    apps = user.applications.all()
    counts = Counter(a.status for a in apps)
    total = len(apps)
    submitted = total - counts.get("Wishlist", 0)
    interviews = counts.get("Interview", 0) + counts.get("Offer", 0)
    by_month = Counter(a.applied_on.strftime("%Y-%m") for a in apps if a.applied_on)
    return {
        "total": total,
        "by_status": {s: counts.get(s, 0) for s in STATUSES},
        "interview_rate": round(100 * interviews / submitted, 1) if submitted else 0.0,
        "offer_rate": round(100 * counts.get("Offer", 0) / submitted, 1) if submitted else 0.0,
        "by_month": dict(sorted(by_month.items())),
    }


@bp.route("/")
@login_required
def dashboard():
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "")
    query = current_user.applications
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(Application.company.ilike(like), Application.role.ilike(like)))
    if status in STATUSES:
        query = query.filter_by(status=status)
    items = query.order_by(Application.applied_on.desc(), Application.id.desc()).all()
    return render_template("dashboard.html", items=items, stats=compute_stats(current_user),
                           statuses=STATUSES, q=q, status=status)


@bp.route("/applications/new", methods=["GET", "POST"])
@login_required
def create():
    item = Application(user_id=current_user.id)
    if request.method == "POST":
        error = _parse_form(item)
        if error:
            flash(error, "error")
        else:
            db.session.add(item)
            db.session.commit()
            flash("Application added.", "success")
            return redirect(url_for("main.dashboard"))
    return render_template("form.html", item=item, statuses=STATUSES, title="Add application")


@bp.route("/applications/<int:app_id>/edit", methods=["GET", "POST"])
@login_required
def edit(app_id):
    item = _own_or_404(app_id)
    if request.method == "POST":
        error = _parse_form(item)
        if error:
            flash(error, "error")
            db.session.rollback()
        else:
            db.session.commit()
            flash("Application updated.", "success")
            return redirect(url_for("main.dashboard"))
    return render_template("form.html", item=item, statuses=STATUSES, title="Edit application")


@bp.route("/applications/<int:app_id>/status", methods=["POST"])
@login_required
def set_status(app_id):
    item = _own_or_404(app_id)
    status = request.form.get("status")
    if status not in STATUSES:
        abort(400)
    item.status = status
    db.session.commit()
    return redirect(url_for("main.dashboard"))


@bp.route("/applications/<int:app_id>/delete", methods=["POST"])
@login_required
def delete(app_id):
    item = _own_or_404(app_id)
    db.session.delete(item)
    db.session.commit()
    flash("Application deleted.", "success")
    return redirect(url_for("main.dashboard"))


@bp.route("/export.csv")
@login_required
def export_csv():
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["company", "role", "status", "location", "salary", "url", "applied_on", "notes"])
    for a in current_user.applications.order_by(Application.applied_on.desc()):
        writer.writerow([a.company, a.role, a.status, a.location or "", a.salary or "",
                         a.url or "", a.applied_on, a.notes or ""])
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=applications.csv"})


# ---------- JSON API (session-authenticated) ----------
@bp.route("/api/applications")
@login_required
def api_applications():
    status = request.args.get("status")
    query = current_user.applications
    if status in STATUSES:
        query = query.filter_by(status=status)
    return jsonify([a.to_dict() for a in query.order_by(Application.applied_on.desc())])


@bp.route("/api/stats")
@login_required
def api_stats():
    return jsonify(compute_stats(current_user))
