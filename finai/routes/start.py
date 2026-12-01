"""Getting-started page, and loading / removing optional sample data."""
from flask import Blueprint, flash, g, redirect, render_template, url_for

from .. import onboarding
from ..db import get_db
from ..demo_data import account_is_empty, load_sample_data, remove_sample_data, sample_count
from .helpers import login_required, run_action

bp = Blueprint("start", __name__)


@bp.route("/getting-started")
@login_required
def index():
    conn = get_db()
    return render_template(
        "getting_started.html", guide=onboarding.checklist(conn, g.user),
        can_load=(not g.user["is_demo"]) and account_is_empty(conn, g.uid),
        samples=sample_count(conn, g.uid) if not g.user["is_demo"] else 0)


@bp.route("/sample/load", methods=["POST"])
@login_required
def load():
    if g.user["is_demo"]:
        flash("This is already a sample account.", "info")
        return redirect(url_for("dashboard.index"))
    run_action(lambda c: load_sample_data(c, g.uid),
               "Sample data added. It is synthetic (made up), so you can explore every screen. Remove it any time.")
    return redirect(url_for("dashboard.index"))


@bp.route("/sample/remove", methods=["POST"])
@login_required
def remove():
    if g.user["is_demo"]:
        flash("Sample accounts keep their data. Use Settings → Reset sample account instead.", "info")
        return redirect(url_for("dashboard.index"))
    ok = run_action(lambda c: remove_sample_data(c, g.uid), "Sample data removed. Your own records were not touched.")
    return redirect(url_for("dashboard.index" if ok else "start.index"))
