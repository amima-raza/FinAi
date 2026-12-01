"""Financial reports and CSV exports."""
import csv
import io

from flask import Blueprint, Response, g, render_template, request

from .. import accounting as acc
from .. import planner
from ..budgeting import budget_report
from ..db import get_db
from ..money import add_months, from_cents, month_bounds, month_key, month_label, month_range, today
from .helpers import login_required

bp = Blueprint("reports", __name__, url_prefix="/reports")


@bp.route("/")
@login_required
def index():
    conn = get_db()
    month = request.args.get("month") or add_months(month_key(today()), -1)
    start, end = month_bounds(month)
    cash_is = acc.income_statement(conn, g.uid, start, end, "cash")
    accr_is = acc.income_statement(conn, g.uid, start, end, "accrual")
    s = acc.monthly_series(conn, g.uid, [month])[0]
    br = budget_report(conn, g.uid, month)
    savings_rate = (s["saved"] - s["withdrawn"]) / s["cash_income"] if s["cash_income"] else None
    reserve_end = acc.balance_of(conn, g.uid, "reserve", end)
    cash_end = acc.balance_of(conn, g.uid, "cash", end)
    ar_end = acc.balance_of(conn, g.uid, "ar", end)
    return render_template("reports/monthly.html", month=month, cash_is=cash_is, accr_is=accr_is, s=s, br=br,
                           savings_rate=savings_rate, reserve_end=reserve_end, cash_end=cash_end, ar_end=ar_end,
                           prev_month=add_months(month, -1), next_month=add_months(month, 1))


@bp.route("/yearly")
@login_required
def yearly():
    conn = get_db()
    end_month = month_key(today())
    months = month_range(add_months(end_month, -11), end_month)
    series = acc.monthly_series(conn, g.uid, months)
    totals = {k: sum(s[k] for s in series) for k in
              ("cash_income", "accrual_income", "expenses", "essential", "saved", "withdrawn")}
    chart = {"labels": [month_label(m) for m in months],
             "cash_income": [from_cents(s["cash_income"]) for s in series],
             "expenses": [from_cents(s["expenses"]) for s in series]}
    start = month_bounds(months[0])[0]
    by_cat = acc.income_statement(conn, g.uid, start, month_bounds(end_month)[1], "cash")
    return render_template("reports/yearly.html", series=series, totals=totals, chart=chart, by_cat=by_cat,
                           plan=planner.current_plan(conn, g.uid))


def _csv(filename, header, rows):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(header)
    w.writerows(rows)
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename={filename}"})


@bp.route("/export/<what>.csv")
@login_required
def export(what):
    conn = get_db()
    if what == "transactions":
        rows = conn.execute(
            "SELECT t.date, t.kind, a.name, t.party, t.description, t.amount_cents FROM transactions t "
            "JOIN accounts a ON a.id=t.account_id WHERE t.user_id=? ORDER BY t.date", (g.uid,)).fetchall()
        return _csv("finai_transactions.csv", ["date", "type", "category", "party", "description", "amount"],
                    [(r[0], r[1], r[2], r[3], r[4], f"{r[5] / 100:.2f}") for r in rows])
    if what == "invoices":
        rows = acc.list_invoices(conn, g.uid)
        return _csv("finai_invoices.csv",
                    ["number", "client", "issue_date", "due_date", "amount", "received", "outstanding", "status"],
                    [(r["number"], r["client"], r["issue_date"], r["due_date"], f"{r['amount_cents'] / 100:.2f}",
                      f"{r['received'] / 100:.2f}", f"{r['outstanding'] / 100:.2f}", r["status"]) for r in rows])
    if what == "journal":
        rows = conn.execute(
            "SELECT e.id, e.date, e.description, a.code, a.name, l.debit_cents, l.credit_cents "
            "FROM journal_entries e JOIN journal_lines l ON l.journal_id=e.id JOIN accounts a ON a.id=l.account_id "
            "WHERE e.user_id=? ORDER BY e.date, e.id, l.id", (g.uid,)).fetchall()
        return _csv("finai_journal.csv", ["entry", "date", "description", "account_code", "account", "debit", "credit"],
                    [(r[0], r[1], r[2], r[3], r[4], f"{r[5] / 100:.2f}", f"{r[6] / 100:.2f}") for r in rows])
    if what == "monthly":
        months = planner.history_months(conn, g.uid, include_current=True)
        series = acc.monthly_series(conn, g.uid, months)
        return _csv("finai_monthly_summary.csv",
                    ["month", "income_received_cash", "income_earned_accrual", "expenses", "essential_expenses",
                     "saved_to_reserve", "withdrawn_from_reserve"],
                    [(s["month"], *(f"{s[k] / 100:.2f}" for k in ("cash_income", "accrual_income", "expenses",
                                                                   "essential", "saved", "withdrawn")))
                     for s in series])
    return Response("Unknown export", status=404)
