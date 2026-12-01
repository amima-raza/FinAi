"""Accounting views: journal, ledgers, trial balance, balance sheet, cash vs accrual."""
from flask import Blueprint, abort, g, render_template, request

from .. import accounting as acc
from ..db import get_db
from ..money import month_bounds, month_key, today
from .helpers import login_required

bp = Blueprint("books", __name__, url_prefix="/accounting")


@bp.route("/")
@login_required
def index():
    conn = get_db()
    month = request.args.get("month") or month_key(today())
    start, end = month_bounds(month)
    cash_is = acc.income_statement(conn, g.uid, start, end, "cash")
    accr_is = acc.income_statement(conn, g.uid, start, end, "accrual")
    problems = acc.check_integrity(conn, g.uid)
    bs = acc.balance_sheet(conn, g.uid)
    return render_template("books/index.html", month=month, cash_is=cash_is, accr_is=accr_is,
                           problems=problems, bs=bs)


@bp.route("/journal")
@login_required
def journal():
    conn = get_db()
    month = request.args.get("month") or ""
    account_id = request.args.get("account", type=int)
    start, end = month_bounds(month) if month else (None, None)
    entries = acc.journal_listing(conn, g.uid, start, end, account_id, limit=300)
    return render_template("books/journal.html", entries=entries, month=month, account_id=account_id,
                           accounts=acc.list_accounts(conn, g.uid))


@bp.route("/ledger/<int:account_id>")
@login_required
def ledger(account_id):
    conn = get_db()
    try:
        account, rows = acc.ledger(conn, g.uid, account_id)
    except acc.AccountingError:
        abort(404)
    return render_template("books/ledger.html", account=account, rows=rows,
                           accounts=acc.list_accounts(conn, g.uid))


@bp.route("/trial-balance")
@login_required
def trial_balance():
    as_of = request.args.get("as_of") or today().isoformat()
    return render_template("books/trial_balance.html", tb=acc.trial_balance(get_db(), g.uid, as_of))


@bp.route("/balance-sheet")
@login_required
def balance_sheet():
    as_of = request.args.get("as_of") or today().isoformat()
    return render_template("books/balance_sheet.html", bs=acc.balance_sheet(get_db(), g.uid, as_of))
