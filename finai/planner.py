"""
planner.py - joins the accounting data with the finance calculations.

Pages call these functions; they read from the database and return plain
dictionaries that the templates display.
"""
from . import accounting as acc
from .forecasting import build_forecast, coefficient_of_variation
from .money import add_months, month_bounds, month_key, month_label, month_range, today
from .smoothing import allocation_plan, auto_baseline


def get_user(conn, user_id):
    return conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()


def current_month():
    return month_key(today())


def history_months(conn, user_id, include_current=False):
    """Complete months from the first recorded activity to last month."""
    first = conn.execute(
        "SELECT MIN(date) FROM journal_entries WHERE user_id=? AND source_type!='opening'",
        (user_id,),
    ).fetchone()[0]
    if not first:
        return []
    last = current_month() if include_current else add_months(current_month(), -1)
    if month_key(first) > last:
        return []
    return month_range(month_key(first), last)


def income_history(conn, user_id, basis="cash"):
    months = history_months(conn, user_id)
    series = acc.monthly_series(conn, user_id, months)
    field = "cash_income" if basis == "cash" else "accrual_income"
    return months, [s[field] for s in series], series


def essential_monthly(conn, user_id, month=None):
    """
    Essential monthly costs = this month's budgets for essential categories,
    or (if none are set) the average essential spending of the last 3 months.
    """
    month = month or current_month()
    budget = conn.execute(
        "SELECT COALESCE(SUM(b.amount_cents),0) FROM budgets b JOIN accounts a ON a.id=b.account_id "
        "WHERE b.user_id=? AND b.period=? AND a.is_essential=1",
        (user_id, month),
    ).fetchone()[0]
    if budget:
        return budget, "budget"
    months = month_range(add_months(month, -3), add_months(month, -1))
    series = acc.monthly_series(conn, user_id, months)
    used = [s["essential"] for s in series if s["essential"] > 0]
    if used:
        return round(sum(used) / len(used)), "average"
    return 0, "none"


def reserve_target(conn, user_id):
    user = get_user(conn, user_id)
    ess, _ = essential_monthly(conn, user_id)
    return round(ess * user["reserve_target_months"])


def baseline(conn, user_id):
    """Monthly 'salary' used for smoothing. User setting, else automatic."""
    user = get_user(conn, user_id)
    if user["baseline_income_cents"]:
        return user["baseline_income_cents"], "set by you"
    _, incomes, _ = income_history(conn, user_id, "cash")
    tax = user["tax_rate_pct"]
    nets = [round(i * (1 - tax / 100)) for i in incomes]
    value = auto_baseline(nets, 6)
    return value, f"average after-tax income of the last {min(6, len(nets))} month(s)"


def current_plan(conn, user_id):
    user = get_user(conn, user_id)
    month = current_month()
    start, end = month_bounds(month)
    cash = acc.balance_of(conn, user_id, "cash")
    reserve = acc.balance_of(conn, user_id, "reserve")
    this = acc.monthly_series(conn, user_id, [month])[0]
    ess_needed, ess_source = essential_monthly(conn, user_id, month)
    essentials_remaining = max(0, ess_needed - this["essential"])
    target = round(ess_needed * user["reserve_target_months"])
    base, base_source = baseline(conn, user_id)
    plan = allocation_plan(
        cash=cash, income_this_month=this["cash_income"],
        essentials_remaining=essentials_remaining, reserve_balance=reserve,
        reserve_target=target, baseline=base,
        savings_rule_pct=user["savings_rule_pct"], tax_rate_pct=user["tax_rate_pct"],
    )
    plan.update({
        "month": month, "month_label": month_label(month), "income_this_month": this["cash_income"],
        "earned_this_month": this["accrual_income"], "spent_this_month": this["expenses"],
        "saved_this_month": this["saved"], "reserve": reserve, "reserve_target": target,
        "essential_monthly": ess_needed, "essential_source": ess_source,
        "essential_spent": this["essential"], "baseline": base, "baseline_source": base_source,
        "reserve_months": (reserve / ess_needed) if ess_needed else None,
        "receivables": acc.balance_of(conn, user_id, "ar"),
        "start": start, "end": end,
    })
    return plan


def forecast(conn, user_id, basis="cash", method=None, window=None, alpha=None, save=True):
    user = get_user(conn, user_id)
    method = method or user["forecast_method"]
    window = window or user["forecast_window"]
    alpha = alpha if alpha is not None else user["ema_alpha"]
    months, values, series = income_history(conn, user_id, basis)
    fc = build_forecast(values, method, window, alpha, horizon=3)
    fc["basis"] = basis
    fc["months"] = months
    fc["labels"] = [month_label(m) for m in months]
    fc["history"] = values
    start = add_months(current_month(), 0)
    fc["future_months"] = [add_months(start, i) for i in range(3)]
    fc["future_labels"] = [month_label(m) for m in fc["future_months"]]
    fc["volatility"] = coefficient_of_variation(values[-12:]) if values else None
    if values:
        recent = values[-12:]
        fc["avg_12"] = round(sum(recent) / len(recent))
        fc["min_12"] = min(recent)
        fc["max_12"] = max(recent)

    # Money already invoiced and due in the forecast months (information only -
    # it is NOT added to the forecast because history already includes invoice payments).
    due = {}
    for inv in acc.list_invoices(conn, user_id, "open"):
        k = month_key(inv["due_date"])
        k = max(k, fc["future_months"][0])
        due[k] = due.get(k, 0) + inv["outstanding"]
    fc["invoiced_due"] = [due.get(m, 0) for m in fc["future_months"]]

    # Save the forecast for the current month so it can be compared with the actual later
    if save and fc["point"] is not None and fc["enough_data"]:
        conn.execute(
            "INSERT INTO forecasts (user_id, period, method, basis, predicted_cents) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(user_id, period, method, basis) DO NOTHING",
            (user_id, fc["future_months"][0], method, basis, fc["point"]),
        )
        conn.commit()
    return fc


def saved_forecasts(conn, user_id):
    """Earlier saved forecasts next to the actual result (once the month is over)."""
    rows = conn.execute(
        "SELECT * FROM forecasts WHERE user_id=? ORDER BY period DESC, method", (user_id,)
    ).fetchall()
    out = []
    for r in rows:
        actual = None
        if r["period"] < current_month():
            s = acc.monthly_series(conn, user_id, [r["period"]])[0]
            actual = s["cash_income"] if r["basis"] == "cash" else s["accrual_income"]
        out.append({**dict(r), "label": month_label(r["period"]), "actual": actual,
                    "error": (r["predicted_cents"] - actual) if actual is not None else None})
    return out
