"""Income and expense records (add, edit, delete, filter)."""
from flask import Blueprint, abort, g, redirect, render_template, request, url_for

from .. import accounting as acc
from ..db import get_db
from ..money import month_bounds, month_key, today
from .helpers import back, form_cents, login_required, run_action

bp = Blueprint("tx", __name__)


def _list(kind):
    conn = get_db()
    month = request.args.get("month") or ""
    account_id = request.args.get("account", type=int)
    q = request.args.get("q", "").strip()
    sql = ("SELECT t.*, a.name account FROM transactions t JOIN accounts a ON a.id=t.account_id "
           "WHERE t.user_id=? AND t.kind=?")
    args = [g.uid, kind]
    if month:
        start, end = month_bounds(month)
        sql += " AND t.date BETWEEN ? AND ?"
        args += [start, end]
    if account_id:
        sql += " AND t.account_id=?"
        args.append(account_id)
    if q:
        sql += " AND (t.description LIKE ? OR t.party LIKE ?)"
        args += [f"%{q}%", f"%{q}%"]
    rows = conn.execute(sql + " ORDER BY t.date DESC, t.id DESC LIMIT 1000", args).fetchall()
    accounts = acc.list_accounts(conn, g.uid, [kind])
    if kind == "expense":
        accounts = [a for a in accounts if a["system_key"] != "bad_debt"]
    total = sum(r["amount_cents"] for r in rows)
    extra = {}
    if kind == "income":
        # invoice payments are income too (cash basis) - show them for completeness
        isql = ("SELECT r.*, i.number, i.client FROM receipts r JOIN invoices i ON i.id=r.invoice_id "
                "WHERE r.user_id=?")
        iargs = [g.uid]
        if month:
            isql += " AND r.date BETWEEN ? AND ?"
            iargs += month_bounds(month)
        extra["receipts"] = conn.execute(isql + " ORDER BY r.date DESC LIMIT 200", iargs).fetchall()
        extra["receipts_total"] = sum(r["amount_cents"] for r in extra["receipts"])
    return render_template("transactions/list.html", kind=kind, rows=rows, accounts=accounts,
                           month=month, account_id=account_id, q=q, total=total,
                           this_month=month_key(today()), **extra)


@bp.route("/income")
@login_required
def income():
    return _list("income")


@bp.route("/expenses")
@login_required
def expenses():
    return _list("expense")


@bp.route("/<kind>/new", methods=["GET", "POST"])
@bp.route("/<kind>/<int:tx_id>/edit", methods=["GET", "POST"])
@login_required
def edit(kind, tx_id=None):
    if kind not in ("income", "expense"):
        abort(404)
    conn = get_db()
    row = None
    if tx_id:
        row = conn.execute("SELECT * FROM transactions WHERE id=? AND user_id=? AND kind=?",
                           (tx_id, g.uid, kind)).fetchone()
        if row is None:
            abort(404)
        row = dict(row)
    if request.method == "POST":
        f = request.form

        def action(c):
            acc.save_transaction(c, g.uid, kind, f.get("date"), int(f.get("account_id") or 0),
                                 form_cents("amount"), f.get("party", "").strip(),
                                 f.get("description", "").strip(), tx_id)
        if run_action(action, "Saved. The double-entry journal was updated automatically."):
            if f.get("add_another"):
                return redirect(url_for("tx.edit", kind=kind))
            return back("tx.income" if kind == "income" else "tx.expenses")
    accounts = acc.list_accounts(conn, g.uid, [kind])
    if kind == "expense":
        accounts = [a for a in accounts if a["system_key"] != "bad_debt"]
    return render_template("transactions/form.html", kind=kind, row=row, accounts=accounts,
                           form=request.form, today=today().isoformat())


@bp.route("/transactions/<int:tx_id>/delete", methods=["POST"])
@login_required
def delete(tx_id):
    row = get_db().execute("SELECT kind FROM transactions WHERE id=? AND user_id=?", (tx_id, g.uid)).fetchone()
    run_action(lambda c: acc.delete_transaction(c, g.uid, tx_id), "Deleted, together with its journal entry.")
    kind = row["kind"] if row else "expense"
    return back("tx.income" if kind == "income" else "tx.expenses")
