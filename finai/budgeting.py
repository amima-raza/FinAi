"""
budgeting.py - monthly budgets and variance analysis.

Variance = Actual expense - Budgeted expense   (formula from the project report)
  * positive variance  -> spent MORE than planned  (unfavourable / over budget)
  * negative variance  -> spent LESS than planned  (favourable / under budget)
"""
from . import accounting as acc
from .money import add_months, month_bounds

NEAR_LIMIT = 0.8   # 80% of a budget used -> "close to limit" warning


def budget_report(conn, user_id, month):
    start, end = month_bounds(month)
    actual = acc.spending_by_account(conn, user_id, start, end)
    budgets = {r["account_id"]: r["amount_cents"] for r in conn.execute(
        "SELECT account_id, amount_cents FROM budgets WHERE user_id=? AND period=?", (user_id, month))}
    rows = []
    for a in acc.list_accounts(conn, user_id, ["expense"]):
        if a["system_key"] == "bad_debt":
            continue
        b = budgets.get(a["id"])
        act = actual.get(a["id"], 0)
        if b is None and act == 0:
            rows.append(_row(a, None, 0))
            continue
        rows.append(_row(a, b, act))
    budgeted_rows = [r for r in rows if r["budget"] is not None]
    total_budget = sum(r["budget"] for r in budgeted_rows)
    total_actual_budgeted = sum(r["actual"] for r in budgeted_rows)
    total_actual = sum(r["actual"] for r in rows)
    return {
        "month": month, "rows": rows,
        "total_budget": total_budget,
        "total_actual": total_actual,
        "total_actual_budgeted": total_actual_budgeted,
        "unbudgeted_actual": total_actual - total_actual_budgeted,
        "total_variance": total_actual_budgeted - total_budget,
        "over_count": sum(1 for r in rows if r["status"] == "over"),
        "near_count": sum(1 for r in rows if r["status"] == "near"),
        "has_budgets": bool(budgeted_rows),
    }


def _row(account, budget, actual):
    if budget is None:
        status = "unbudgeted" if actual else "none"
        return {"account_id": account["id"], "name": account["name"], "essential": account["is_essential"],
                "budget": None, "actual": actual, "variance": None, "pct": None, "status": status,
                "remaining": None}
    variance = actual - budget
    pct = (actual / budget) if budget else (1.0 if actual else 0.0)
    if actual > budget:
        status = "over"
    elif budget and pct >= NEAR_LIMIT:
        status = "near"
    else:
        status = "ok"
    return {"account_id": account["id"], "name": account["name"], "essential": account["is_essential"],
            "budget": budget, "actual": actual, "variance": variance, "pct": pct, "status": status,
            "remaining": budget - actual}


def save_budgets(conn, user_id, month, amounts):
    """amounts: {account_id: cents or None}. None/blank removes the budget."""
    valid = {a["id"] for a in acc.list_accounts(conn, user_id, ["expense"])}
    for account_id, cents in amounts.items():
        if account_id not in valid:
            continue
        if cents is None:
            conn.execute("DELETE FROM budgets WHERE user_id=? AND account_id=? AND period=?",
                         (user_id, account_id, month))
        else:
            conn.execute(
                "INSERT INTO budgets (user_id, account_id, period, amount_cents) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(user_id, account_id, period) DO UPDATE SET amount_cents=excluded.amount_cents, is_sample=0",
                (user_id, account_id, month, cents),
            )


def copy_previous(conn, user_id, month):
    prev = add_months(month, -1)
    rows = conn.execute("SELECT account_id, amount_cents FROM budgets WHERE user_id=? AND period=?",
                        (user_id, prev)).fetchall()
    for r in rows:
        conn.execute(
            "INSERT INTO budgets (user_id, account_id, period, amount_cents) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(user_id, account_id, period) DO NOTHING",
            (user_id, r["account_id"], month, r["amount_cents"]),
        )
    return len(rows)
