"""Invoices (income earned) and receipts (cash received against invoices)."""
from datetime import timedelta

from flask import Blueprint, abort, g, redirect, render_template, request, url_for

from .. import accounting as acc
from ..db import get_db
from ..money import today
from .helpers import back, form_cents, login_required, run_action

bp = Blueprint("invoices", __name__, url_prefix="/invoices")


@bp.route("/")
@login_required
def index():
    status = request.args.get("status") or None
    conn = get_db()
    rows = acc.list_invoices(conn, g.uid, status)
    every = acc.list_invoices(conn, g.uid)
    summary = {
        "earned": sum(i["amount_cents"] for i in every),
        "received": sum(i["received"] for i in every),
        "outstanding": sum(i["outstanding"] for i in every),
        "overdue": sum(i["outstanding"] for i in every if i["status"] == "overdue"),
        "written_off": sum(i["amount_cents"] - i["received"] for i in every if i["written_off"]),
    }
    return render_template("invoices/list.html", rows=rows, status=status, summary=summary)


@bp.route("/new", methods=["GET", "POST"])
@bp.route("/<int:invoice_id>/edit", methods=["GET", "POST"])
@login_required
def edit(invoice_id=None):
    conn = get_db()
    row = None
    if invoice_id:
        row = conn.execute("SELECT * FROM invoices WHERE id=? AND user_id=?", (invoice_id, g.uid)).fetchone()
        if row is None:
            abort(404)
        row = dict(row)
    if request.method == "POST":
        f = request.form
        saved = {}

        def action(c):
            saved["id"] = acc.save_invoice(c, g.uid, f.get("client", ""), f.get("description", "").strip(),
                                           f.get("issue_date"), f.get("due_date"), form_cents("amount"),
                                           f.get("number", "").strip() or None, invoice_id)
            if not invoice_id and f.get("paid_now"):
                fee = form_cents("fee", required=False) or 0
                acc.add_receipt(c, g.uid, saved["id"], f.get("issue_date"), form_cents("amount"), fee,
                                f.get("method", ""))
        if run_action(action, "Invoice saved: Accounts Receivable and Income were updated."):
            return redirect(url_for("invoices.view", invoice_id=saved["id"]))
    t = today()
    defaults = {"issue_date": t.isoformat(), "due_date": (t + timedelta(days=14)).isoformat(),
                "number": acc.next_invoice_number(conn, g.uid)}
    return render_template("invoices/form.html", row=row, form=request.form, defaults=defaults)


@bp.route("/<int:invoice_id>")
@login_required
def view(invoice_id):
    conn = get_db()
    inv = next((i for i in acc.list_invoices(conn, g.uid) if i["id"] == invoice_id), None)
    if inv is None:
        abort(404)
    receipts = conn.execute("SELECT * FROM receipts WHERE invoice_id=? ORDER BY date", (invoice_id,)).fetchall()
    journal = [e for e in acc.journal_listing(conn, g.uid)
               if (e["source_type"] in ("invoice", "writeoff") and e["source_id"] == invoice_id)
               or (e["source_type"] == "receipt" and e["source_id"] in [r["id"] for r in receipts])]
    journal.sort(key=lambda e: (e["date"], e["id"]))
    return render_template("invoices/view.html", inv=inv, receipts=receipts, journal=journal,
                           today=today().isoformat())


@bp.route("/<int:invoice_id>/receipt", methods=["POST"])
@login_required
def add_receipt(invoice_id):
    f = request.form
    run_action(lambda c: acc.add_receipt(c, g.uid, invoice_id, f.get("date"), form_cents("amount"),
                                         form_cents("fee", required=False) or 0, f.get("method", "")),
               "Payment recorded: Cash increased and Accounts Receivable decreased (income is not counted twice).")
    return redirect(url_for("invoices.view", invoice_id=invoice_id))


@bp.route("/receipt/<int:receipt_id>/delete", methods=["POST"])
@login_required
def delete_receipt(receipt_id):
    row = get_db().execute("SELECT invoice_id FROM receipts WHERE id=? AND user_id=?",
                           (receipt_id, g.uid)).fetchone()
    if row is None:
        abort(404)
    run_action(lambda c: acc.delete_receipt(c, g.uid, receipt_id), "Payment deleted.")
    return redirect(url_for("invoices.view", invoice_id=row["invoice_id"]))


@bp.route("/<int:invoice_id>/writeoff", methods=["POST"])
@login_required
def write_off(invoice_id):
    run_action(lambda c: acc.write_off_invoice(c, g.uid, invoice_id, request.form.get("date")),
               "Invoice written off as a bad debt.")
    return redirect(url_for("invoices.view", invoice_id=invoice_id))


@bp.route("/<int:invoice_id>/restore", methods=["POST"])
@login_required
def restore(invoice_id):
    run_action(lambda c: acc.restore_invoice(c, g.uid, invoice_id), "Write-off reversed.")
    return redirect(url_for("invoices.view", invoice_id=invoice_id))


@bp.route("/<int:invoice_id>/delete", methods=["POST"])
@login_required
def delete(invoice_id):
    run_action(lambda c: acc.delete_invoice(c, g.uid, invoice_id), "Invoice and its payments deleted.")
    return back("invoices.index")
