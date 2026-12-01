"""Monthly budgets and variance analysis."""
from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from .. import budgeting
from ..db import get_db
from ..money import add_months, from_cents, month_key, to_cents, today
from .helpers import login_required, run_action

bp = Blueprint("budgets", __name__, url_prefix="/budgets")


@bp.route("/")
@login_required
def index():
    month = request.args.get("month") or month_key(today())
    br = budgeting.budget_report(get_db(), g.uid, month)
    rows = [r for r in br["rows"] if r["budget"] is not None or r["actual"]]
    chart = {
        "labels": [r["name"] for r in rows],
        "budget": [from_cents(r["budget"] or 0) for r in rows],
        "actual": [from_cents(r["actual"]) for r in rows],
    }
    return render_template("budgets.html", br=br, month=month, chart=chart,
                           prev_month=add_months(month, -1), next_month=add_months(month, 1))


@bp.route("/save", methods=["POST"])
@login_required
def save():
    month = request.form.get("month")

    def action(c):
        amounts = {}
        for key, value in request.form.items():
            if key.startswith("budget_"):
                amounts[int(key[7:])] = to_cents(value) if value.strip() else None
        budgeting.save_budgets(c, g.uid, month, amounts)
    run_action(action, "Budgets saved.")
    return redirect(url_for("budgets.index", month=month))


@bp.route("/copy", methods=["POST"])
@login_required
def copy():
    month = request.form.get("month")
    result = {}
    run_action(lambda c: result.setdefault("n", budgeting.copy_previous(c, g.uid, month)))
    flash(f"Copied {result.get('n', 0)} budget(s) from last month (existing ones were kept).", "success")
    return redirect(url_for("budgets.index", month=month))
