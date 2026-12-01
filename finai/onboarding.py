"""
onboarding.py - the "getting started" checklist for new users.

Each step is ticked automatically when the user has recorded the matching data.
Steps marked optional are not needed to use the app.
"""
from flask import url_for

from . import accounting as acc
from . import planner


def _count(conn, sql, uid):
    return conn.execute(sql, (uid,)).fetchone()[0]


def is_blank(conn, uid):
    """True when the user has recorded nothing yet (opening balances do not count)."""
    return all(_count(conn, f"SELECT COUNT(*) FROM {t} WHERE user_id=?", uid) == 0
               for t in ("transactions", "invoices", "receipts", "reserve_transfers"))


def checklist(conn, user):
    uid = user["id"]
    income = _count(conn, "SELECT COUNT(*) FROM transactions WHERE user_id=? AND kind='income'", uid) \
        + _count(conn, "SELECT COUNT(*) FROM receipts WHERE user_id=?", uid)
    expense = _count(conn, "SELECT COUNT(*) FROM transactions WHERE user_id=? AND kind='expense'", uid)
    invoices = _count(conn, "SELECT COUNT(*) FROM invoices WHERE user_id=?", uid)
    budgets = _count(conn, "SELECT COUNT(*) FROM budgets WHERE user_id=?", uid)
    transfers = _count(conn, "SELECT COUNT(*) FROM reserve_transfers WHERE user_id=?", uid)
    months = len(planner.history_months(conn, uid))
    steps = [
        dict(key="income", title="Record your first income",
             text="Money you received, such as a client payment or a platform payout.",
             url=url_for("tx.edit", kind="income"), button="Add income", required=True, done=income > 0),
        dict(key="expense", title="Record an expense",
             text="Rent, bills, food or anything else you paid for.",
             url=url_for("tx.edit", kind="expense"), button="Add expense", required=True, done=expense > 0),
        dict(key="budget", title="Set a monthly budget",
             text="Choose how much you want to spend in each category.",
             url=url_for("budgets.index"), button="Set budgets", required=True, done=budgets > 0),
        dict(key="invoice", title="Create an invoice",
             text="For work you bill a client and get paid for later.",
             url=url_for("invoices.edit"), button="Create invoice", required=False, done=invoices > 0),
        dict(key="reserve", title="Move money into your reserve",
             text="Save some of a good month for a slower one.",
             url=url_for("smoothing.index"), button="Open reserve", required=False, done=transfers > 0),
        dict(key="start", title="Add your starting balances",
             text="What you already have in cash and savings.",
             url=url_for("settings.index"), button="Open settings", required=False,
             done=bool(user["opening_cash_cents"] or user["opening_reserve_cents"])),
        dict(key="forecast", title="See your income forecast",
             text="Appears once you have a few full months of income recorded.",
             url=url_for("forecast.index"), button="Open forecast", required=False, done=months >= 3),
    ]
    done = sum(1 for s in steps if s["done"])
    required = [s for s in steps if s["required"]]
    return {"steps": steps, "done": done, "total": len(steps),
            "required_done": sum(1 for s in required if s["done"]), "required_total": len(required),
            "complete": all(s["done"] for s in required)}
