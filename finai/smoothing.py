"""
smoothing.py - income smoothing with a reserve fund ("pay yourself a salary").

The idea
--------
Pick a BASELINE: the amount you pay yourself every month, like a salary.
  * In a HIGH month (income after tax > baseline):
        the surplus goes INTO the reserve fund.
  * In a LOW month (income after tax < baseline):
        the gap is taken OUT of the reserve fund (if there is enough).
Your spending money then stays close to the baseline even though income jumps
up and down.

This is personal cash planning. It does NOT change any accounting record -
moving money to the reserve is an asset-to-asset transfer, never an expense.
"""
from .forecasting import std_dev


def auto_baseline(net_incomes, months=6):
    """Default baseline = average of the last `months` months of after-tax income."""
    recent = net_incomes[-months:]
    if not recent:
        return 0
    return round(sum(recent) / len(recent))


def simulate(incomes, baseline, start_reserve=0, tax_rate_pct=0.0, labels=None):
    """
    Simulate the reserve rule month by month.

    incomes: list of monthly income in cents (oldest first)
    Returns rows + a summary showing how much steadier spending money becomes.
    """
    rows = []
    reserve = start_reserve
    for i, income in enumerate(incomes):
        tax = round(income * tax_rate_pct / 100)
        net = income - tax
        deposit = withdraw = shortfall = 0
        if net >= baseline:
            deposit = net - baseline
            reserve += deposit
            pay = baseline
        else:
            need = baseline - net
            withdraw = min(need, reserve)
            reserve -= withdraw
            pay = net + withdraw
            shortfall = need - withdraw
        rows.append({
            "label": labels[i] if labels else f"Month {i + 1}",
            "income": income, "tax": tax, "net": net, "deposit": deposit,
            "withdraw": withdraw, "pay": pay, "shortfall": shortfall, "reserve": reserve,
        })

    nets = [r["net"] for r in rows]
    pays = [r["pay"] for r in rows]
    summary = {
        "months": len(rows),
        "baseline": baseline,
        "raw_std": std_dev(nets),
        "smoothed_std": std_dev(pays),
        "reduction_pct": (1 - std_dev(pays) / std_dev(nets)) * 100 if std_dev(nets) else 0,
        "shortfall_months": sum(1 for r in rows if r["shortfall"] > 0),
        "total_shortfall": sum(r["shortfall"] for r in rows),
        "min_reserve": min((r["reserve"] for r in rows), default=start_reserve),
        "end_reserve": reserve,
        "total_saved": sum(r["deposit"] for r in rows),
        "total_withdrawn": sum(r["withdraw"] for r in rows),
    }
    return {"rows": rows, "summary": summary}


def allocation_plan(cash, income_this_month, essentials_remaining, reserve_balance,
                    reserve_target, baseline, savings_rule_pct, tax_rate_pct):
    """
    The 6-step allocation from the project report (section 7.4).

    1. Cleared cash available   (money actually in Cash & Bank - unpaid invoices NOT included)
    2. Essential expenses still to pay this month
    3. Tax provision            (tax rate x income received this month)
    4. Suggested reserve contribution
         = the larger of  savings rule %  x income  and  income above baseline
           (only the savings-rule part once the reserve has reached its target)
    5. Safe-to-spend            = cash - essentials - tax - reserve contribution
    6. If that is negative, check whether the reserve can cover the shortfall.
    All values in cents.
    """
    tax = round(max(income_this_month, 0) * tax_rate_pct / 100)
    base_saving = round(max(income_this_month, 0) * savings_rule_pct / 100)
    surplus = max(0, income_this_month - tax - baseline) if baseline else 0
    if reserve_balance < reserve_target:
        # Save the surplus above baseline (but no more than needed to reach the
        # target), and never less than the savings rule.
        suggested = max(base_saving, min(surplus, reserve_target - reserve_balance))
    else:
        suggested = base_saving

    free_after_must_pay = cash - essentials_remaining - tax
    suggested = max(0, min(suggested, free_after_must_pay))
    safe_to_spend = free_after_must_pay - suggested

    shortfall = max(0, -safe_to_spend)
    reserve_cover = min(shortfall, reserve_balance)
    return {
        "cash": cash,
        "essentials_remaining": essentials_remaining,
        "tax": tax,
        "suggested_saving": suggested,
        "safe_to_spend": max(0, safe_to_spend),
        "shortfall": shortfall,
        "reserve_cover": reserve_cover,
        "uncovered": shortfall - reserve_cover,
        "surplus_above_baseline": surplus,
        "base_saving": base_saving,
    }
