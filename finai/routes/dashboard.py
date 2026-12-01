"""Dashboard (home page) and the behavioural nudges page."""
from flask import Blueprint, g, render_template

from .. import accounting as acc
from .. import nudges, onboarding, planner
from ..budgeting import budget_report
from ..db import get_db
from ..demo_data import account_is_empty, sample_count
from ..money import add_months, from_cents, month_bounds, month_label, month_range
from .helpers import login_required

bp = Blueprint("dashboard", __name__)


def _context(conn, uid):
    plan = planner.current_plan(conn, uid)
    fc = planner.forecast(conn, uid, "cash")
    return plan, fc


@bp.route("/")
@login_required
def index():
    conn = get_db()
    uid = g.uid
    if onboarding.is_blank(conn, uid) and not g.user["is_demo"]:
        return render_template("dashboard_welcome.html", guide=onboarding.checklist(conn, g.user),
                               can_load=account_is_empty(conn, uid), samples=sample_count(conn, uid))
    plan, fc = _context(conn, uid)
    months = month_range(add_months(plan["month"], -11), plan["month"])
    series = acc.monthly_series(conn, uid, months)
    br = budget_report(conn, uid, plan["month"])
    tips = nudges.generate(conn, uid, plan, fc, g.user["currency"])
    open_invoices = acc.list_invoices(conn, uid, "open")
    recent = conn.execute(
        "SELECT t.*, a.name account FROM transactions t JOIN accounts a ON a.id=t.account_id "
        "WHERE t.user_id=? ORDER BY t.date DESC, t.id DESC LIMIT 6", (uid,)).fetchall()

    spend = sorted([r for r in br["rows"] if r["actual"] > 0], key=lambda r: -r["actual"])
    if len(spend) > 6:   # never more than 6 colours: fold the rest into "Other"
        rest = spend[5:]
        spend = spend[:5] + [{"name": f"Other ({len(rest)} categories)", "actual": sum(r["actual"] for r in rest)}]
    chart = {
        "labels": [month_label(m) for m in months],
        "cash_income": [from_cents(s["cash_income"]) for s in series],
        "accrual_income": [from_cents(s["accrual_income"]) for s in series],
        "expenses": [from_cents(s["expenses"]) for s in series],
        "net_saved": [from_cents(s["saved"] - s["withdrawn"]) for s in series],
        "reserve": [from_cents(acc.balance_of(conn, uid, "reserve", month_bounds(m)[1])) for m in months],
        "spend_labels": [r["name"] for r in spend[:6]],
        "spend_values": [from_cents(r["actual"]) for r in spend[:6]],
    }
    # Budgets closest to (or over) their limit first
    dash_budgets = sorted([r for r in br["rows"] if r["budget"] is not None],
                          key=lambda r: -(r["pct"] or 0))[:6]
    return render_template("dashboard.html", plan=plan, fc=fc, br=br, tips=tips[:3], n_tips=len(tips),
                           dash_budgets=dash_budgets,
                           open_invoices=open_invoices[:5], recent=recent, chart=chart,
                           series=series, months=months)


@bp.route("/nudges")
@login_required
def all_nudges():
    conn = get_db()
    plan, fc = _context(conn, g.uid)
    tips = nudges.generate(conn, g.uid, plan, fc, g.user["currency"])
    return render_template("nudges.html", tips=tips, plan=plan)
