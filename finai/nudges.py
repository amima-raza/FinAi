"""
nudges.py - behavioural finance reminders.

Rules turn the user's numbers into short, supportive messages. Following the
"budgeting app trap" research cited in the report, the wording is neutral and
helpful - it informs, it does not scold - and only the most relevant few are
shown at once.

Each nudge: {level, icon, title, text, link}
level: 'good' | 'info' | 'warning' | 'critical'  (shown with an icon + label,
never colour alone)
"""
from . import accounting as acc
from .budgeting import budget_report
from .money import fmt, today

LEVEL_ORDER = {"critical": 0, "warning": 1, "info": 2, "good": 3}


def generate(conn, user_id, plan, fc, currency="USD"):
    m = lambda c: fmt(c, currency)  # noqa: E731
    out = []

    # 1. Budget alerts
    br = budget_report(conn, user_id, plan["month"])
    for r in br["rows"]:
        if r["status"] == "over":
            out.append(_n("warning", "exclamation-triangle", f"{r['name']} is over budget",
                          f"You've spent {m(r['actual'])} of a {m(r['budget'])} budget "
                          f"({m(r['variance'])} over). Consider trimming other flexible categories this month.",
                          "budgets.index"))
        elif r["status"] == "near":
            out.append(_n("info", "speedometer2", f"{r['name']} is close to its budget",
                          f"{r['pct'] * 100:.0f}% used - {m(r['remaining'])} left for the rest of the month.",
                          "budgets.index"))

    # 2. Reserve health
    ess = plan["essential_monthly"]
    if ess:
        months_cover = plan["reserve"] / ess
        if months_cover < 1:
            out.append(_n("critical", "shield-exclamation", "Your reserve covers less than one month",
                          f"The reserve fund ({m(plan['reserve'])}) would pay about {months_cover:.1f} months "
                          f"of essential costs ({m(ess)}/month). Small, regular transfers in good months help.",
                          "smoothing.index"))
        elif plan["reserve"] >= plan["reserve_target"] > 0:
            out.append(_n("good", "trophy", "Reserve target reached",
                          f"Your reserve ({m(plan['reserve'])}) covers {months_cover:.1f} months of essentials. "
                          "Extra income can now go to other goals.", "smoothing.index"))
        else:
            out.append(_n("info", "piggy-bank", "Building your reserve",
                          f"Reserve covers {months_cover:.1f} months of essentials; target is "
                          f"{m(plan['reserve_target'])}.", "smoothing.index"))

    # 3. High-income month -> save some
    avg = fc.get("avg_12")
    if avg and plan["income_this_month"] > avg * 1.2 and plan["suggested_saving"] > plan["saved_this_month"]:
        to_save = plan["suggested_saving"] - plan["saved_this_month"]
        out.append(_n("good", "graph-up-arrow", "Above-average income this month",
                      f"You've received {m(plan['income_this_month'])}, more than your 12-month average "
                      f"({m(avg)}). Consider moving {m(to_save)} to your reserve fund.",
                      "smoothing.index"))

    # 4. Forecast shortfall
    if fc.get("point") is not None and ess and fc["point"] < ess:
        gap = ess - fc["point"]
        covered = "Your reserve can cover this gap." if plan["reserve"] >= gap else \
            "Your reserve may not be enough to cover this gap."
        label = fc["future_labels"][0] if fc.get("future_labels") else "the coming month"
        out.append(_n("warning", "cloud-drizzle", f"Forecast income for {label} may be below essential costs",
                      f"Forecast income {m(fc['point'])} vs essentials {m(ess)}. {covered}",
                      "forecast.index"))

    # 5. Shortfall right now
    if plan["shortfall"] > 0:
        out.append(_n("critical", "wallet2", "Cash may not cover this month's essentials",
                      f"After essentials and tax there is a gap of {m(plan['shortfall'])}. "
                      + (f"Your reserve can cover {m(plan['reserve_cover'])} of it."
                         if plan["reserve_cover"] else "Consider following up on unpaid invoices."),
                      "smoothing.index"))

    # 6. Overdue invoices
    overdue = [i for i in acc.list_invoices(conn, user_id, "overdue")]
    if overdue:
        total = sum(i["outstanding"] for i in overdue)
        oldest = min(overdue, key=lambda i: i["due_date"])
        days = (today() - _d(oldest["due_date"])).days
        out.append(_n("warning", "receipt", f"{len(overdue)} invoice(s) still unpaid",
                      f"{m(total)} is overdue. The oldest ({oldest['number']}, {oldest['client']}) "
                      f"was due {days} days ago - a friendly reminder may help.", "invoices.index"))

    # 7. Volatility education
    vol = fc.get("volatility")
    if vol is not None and vol > 0.4 and fc.get("n_months", 0) >= 6:
        out.append(_n("info", "activity", "Your income is highly variable",
                      f"Monthly income varies by about {vol * 100:.0f}% around its average. "
                      "Paying yourself a fixed 'salary' from the reserve can make spending steadier.",
                      "smoothing.index"))

    out.sort(key=lambda n: LEVEL_ORDER[n["level"]])
    return out


def _n(level, icon, title, text, link):
    return {"level": level, "icon": icon, "title": title, "text": text, "link": link}


def _d(s):
    from datetime import date
    return date.fromisoformat(s)
