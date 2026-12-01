"""
demo_data.py - creates SAMPLE (demo) users with SYNTHETIC (made-up) data.

The people below are FICTIONAL. They are not real users of the app and did not come
from any dataset. Each shows a different kind of irregular income.

!! Everything created here is simulated for demonstration only. !!
It is not real freelancer data and must never be presented as real evidence.

How the demo is built
---------------------
* 14 months of history ending today (so the demo always looks current).
* Monthly income follows a fixed high/low pattern to show irregular income.
* Project (invoice) sizes, clients, dates and payments are all invented. No dataset is used.
* Every record is posted through the normal accounting functions, so the demo
  books are balanced exactly like real user data.
"""
import random
from datetime import date, timedelta

from werkzeug.security import generate_password_hash

from . import accounting as acc
from .budgeting import save_budgets
from .money import add_months, month_bounds, month_key

DEMO_EMAIL = "demo@finai.app"
DEMO_PASSWORD = "demo1234"

# Monthly income multiplier pattern (1.0 = typical month): highs and lows.
PATTERN = [1.35, 0.55, 0.95, 1.6, 0.45, 1.1, 0.7, 1.75, 0.6, 1.05, 1.3, 0.5, 1.25, 0.85]
CLIENTS = ["Northwind Studio", "BlueRiver Apps", "Pixel & Co", "GreenLeaf Retail",
           "Atlas Analytics", "Sunrise Bakery", "Kite Media", "Orbit Labs"]
WORK = ["Logo & brand kit", "Landing page build", "Data cleaning in Excel", "Python scraping script",
        "Dashboard in Power BI", "WordPress fixes", "Social media graphics", "Report write-up"]


# Invented project sizes in USD (illustrative only)
PROJECT_SIZES = [100, 140, 180, 240, 320]


# Fictional sample users. Money values are USD.
#   months     months of history           typical   typical monthly invoiced income (0 = no invoices)
#   gig        (chance per week, low, high) of a direct platform payout
#   rent/cost  monthly rent, and a multiplier for all other living costs
#   keep/threshold  cash buffer kept, and income above which the user saves
BASE = {"months": 14, "typical": 900, "sizes": PROJECT_SIZES, "gig": (0.6, 20, 60), "rent": 350,
        "cost": 1.0, "software": 24.99, "opening": (500, 200), "keep": 450, "threshold": 850,
        "payout": 840, "invoices_now": True, "gift": True, "tax": 0, "save_pct": 15, "target": 3}

PROFILES = [
    dict(BASE, email=DEMO_EMAIL, password=DEMO_PASSWORD, name="Demo Freelancer",
         role="General freelancer", seed=42),
    dict(BASE, email="ayesha@example.com", password="Ayesha@123", name="Ayesha Khan (Sample)",
         role="New freelancer: Fiverr graphic designer", seed=7, months=7, typical=450,
         sizes=[50, 80, 100, 150], gig=(0.3, 10, 40), rent=150, cost=0.6, software=12.99,
         opening=(300, 50), keep=250, threshold=450, payout=380, gift=False, save_pct=10, target=2),
    dict(BASE, email="bilal@example.com", password="Bilal@123", name="Bilal Ahmed (Sample)",
         role="Experienced freelancer: Upwork developer, several clients", seed=11, typical=2600,
         sizes=[300, 450, 600, 900, 1200], gig=(0.15, 40, 120), rent=650, cost=1.6, software=79.0,
         opening=(1800, 3500), keep=1400, threshold=2000, payout=1500, tax=5, save_pct=20, target=6),
    dict(BASE, email="hamza@example.com", password="Hamza@123", name="Hamza Ali (Sample)",
         role="Platform worker: delivery rider, small frequent payouts", seed=23, months=10,
         typical=0, gig=(0.97, 110, 260), rent=180, cost=0.75, software=0,
         opening=(350, 100), keep=300, threshold=620, payout=210, invoices_now=False, gift=False,
         save_pct=10, target=2),
    dict(BASE, email="sara@example.com", password="Sara@123", name="Sara Malik (Sample)",
         role="Student with a side hustle: part-time content writing", seed=31, months=9, typical=260,
         sizes=[30, 50, 70, 90], gig=(0.25, 10, 35), rent=0, cost=0.45, software=0,
         opening=(250, 100), keep=150, threshold=240, payout=160, gift=False, save_pct=15, target=2),
]


def profile_for(email):
    return next((p for p in PROFILES if p["email"] == email), None)


def create_demo_user(conn, email=DEMO_EMAIL):
    """Delete this sample user (if it is a demo account) and create it again."""
    profile = profile_for(email)
    if profile is None:
        raise acc.AccountingError("This is not a sample account.")
    conn.execute("DELETE FROM users WHERE email=? AND is_demo=1", (email,))
    cur = conn.execute(
        "INSERT INTO users (name, email, password_hash, currency, tax_rate_pct, savings_rule_pct, "
        "reserve_target_months, forecast_method, forecast_window, ema_alpha, is_demo) "
        "VALUES (?, ?, ?, 'USD', ?, ?, ?, 'ema', 3, 0.4, 1)",
        (profile["name"], email, generate_password_hash(profile["password"]),
         profile["tax"], profile["save_pct"], profile["target"]),
    )
    uid = cur.lastrowid
    acc.create_default_accounts(conn, uid)
    _seed(conn, uid, date.today(), profile)
    conn.commit()
    return uid


def ensure_demo_users(conn):
    """Create any missing sample users. Existing accounts are never touched."""
    for profile in PROFILES:
        if not conn.execute("SELECT 1 FROM users WHERE email=?", (profile["email"],)).fetchone():
            create_demo_user(conn, profile["email"])


def _seed(conn, uid, today, p):
    rng = random.Random(p["seed"])
    sizes = p["sizes"]
    pattern = PATTERN[-p["months"]:]
    cost = p["cost"]
    accounts = {a["name"]: a["id"] for a in acc.list_accounts(conn, uid)}
    gig = accounts["Gig / Platform Earnings"]
    other_income = accounts["Other Income"]

    cur_month = month_key(today)
    first_month = add_months(cur_month, -len(pattern))
    acc.set_opening_balances(conn, uid, p["opening"][0] * 100, p["opening"][1] * 100, f"{first_month}-01")

    events = []   # (date, priority, function)
    invoice_ids = {}

    def add(d, prio, fn):
        events.append((d, prio, fn))

    def expense(d, name, usd, payee=""):
        cents = int(round(usd * 100))
        add(d, 2, lambda: acc.save_transaction(conn, uid, "expense", d.isoformat(), accounts[name],
                                               cents, payee, name))

    n_inv = 0
    for i, mult in enumerate(pattern + [1.0]):
        month = add_months(first_month, i)
        y, m = int(month[:4]), int(month[5:7])
        start = date(y, m, 1)
        days = (date.fromisoformat(month_bounds(month)[1]) - start).days + 1

        def day(n):
            return start + timedelta(days=min(n, days) - 1)

        # ---- income: invoices -----------------------
        target = p["typical"] * mult
        earned = 0
        while earned < target * 0.8:
            size = rng.choice(sizes)
            size = round(size * rng.uniform(0.8, 1.2) / 5) * 5
            n_inv += 1
            client = rng.choice(CLIENTS)
            issue = day(rng.randint(2, 26))
            due = issue + timedelta(days=14)
            key = f"inv{n_inv}"
            amount = int(size * 100)

            def make_inv(key=key, client=client, issue=issue, due=due, amount=amount, n=n_inv):
                invoice_ids[key] = acc.save_invoice(
                    conn, uid, client, rng.choice(WORK), issue.isoformat(), due.isoformat(),
                    amount, number=f"INV-{n:04d}")
            add(issue, 0, make_inv)

            # payment behaviour
            r = rng.random()
            platform = rng.random() < 0.5
            fee = int(amount * 0.10) if platform else 0
            method = "Platform payout" if platform else "Bank transfer"
            if n_inv == 9:   # one client never pays -> written off later
                add(due + timedelta(days=75), 3,
                    lambda key=key, d=due + timedelta(days=75):
                        acc.write_off_invoice(conn, uid, invoice_ids[key], d.isoformat()))
            elif r < 0.12:   # paid in two parts
                half = amount // 2
                d1 = issue + timedelta(days=rng.randint(3, 10))
                d2 = due + timedelta(days=rng.randint(5, 20))
                add(d1, 1, lambda key=key, d=d1, a=half, f=fee // 2, mth=method:
                    acc.add_receipt(conn, uid, invoice_ids[key], d.isoformat(), a, f, mth))
                add(d2, 1, lambda key=key, d=d2, a=amount - half, f=fee - fee // 2, mth=method:
                    acc.add_receipt(conn, uid, invoice_ids[key], d.isoformat(), a, f, mth))
            else:            # paid in full, sometimes late (next month)
                d = issue + timedelta(days=rng.randint(4, 30))
                add(d, 1, lambda key=key, d=d, a=amount, f=fee, mth=method:
                    acc.add_receipt(conn, uid, invoice_ids[key], d.isoformat(), a, f, mth))
            earned += size

        # small weekly gig payouts (delivery / micro-tasks)
        for wk in range(4):
            chance, low, high = p["gig"]
            if rng.random() < chance:
                d = day(7 * wk + 6)
                cents = int(rng.uniform(low, high) * mult * 100)
                add(d, 1, lambda d=d, c=cents: acc.save_transaction(
                    conn, uid, "income", d.isoformat(), gig, c, "Gig platform", "Weekly gig payout"))
        if i == 6 and p["gift"]:
            add(day(15), 1, lambda d=day(15): acc.save_transaction(
                conn, uid, "income", d.isoformat(), other_income, 8000, "Family", "Eid gift"))

        # ---- expenses -------------------------------------------------------
        if p["rent"]:
            expense(day(1), "Rent", p["rent"], "Landlord")
        expense(day(5), "Internet & Phone", 30 * max(cost, 0.5), "ISP")
        expense(day(10), "Utilities", rng.uniform(45, 85) * cost, "Electric & gas")
        if p["software"]:
            expense(day(3), "Software & Subscriptions", p["software"], "Work tools")
        for wk in range(4):
            expense(day(2 + 7 * wk), "Groceries", rng.uniform(38, 58) * cost, "Supermarket")
        expense(day(12), "Transport", rng.uniform(25, 60) * cost, "Fuel / ride")
        for _ in range(rng.randint(2, 4)):
            expense(day(rng.randint(1, 28)), "Dining & Entertainment", rng.uniform(10, 32) * cost, "Cafe")
        expense(day(rng.randint(8, 25)), "Shopping", rng.uniform(20, 70) * (0.6 + mult * 0.5) * cost, "Store")
        if rng.random() < 0.35:
            expense(day(rng.randint(5, 25)), "Health", rng.uniform(15, 60) * cost, "Pharmacy")
        if rng.random() < 0.2:
            expense(day(rng.randint(5, 25)), "Education & Courses", rng.uniform(10, 40) * cost, "Online course")

        # ---- month end: income smoothing decision ----------------------------
        if month != cur_month:
            add(day(28), 4, lambda month=month, d=day(28): _month_end(conn, uid, month, d, p))

    # Current month: keep only what has happened up to today, plus a few
    # guaranteed events so the dashboard has something to show.
    events = [e for e in events if e[0] <= today]
    events.sort(key=lambda e: (e[0], e[1]))
    for _, _, fn in events:
        try:
            fn()
        except acc.AccountingError:
            pass   # e.g. a planned transfer that the balance cannot support

    _ensure_current_month_activity(conn, uid, today, accounts, p)
    _seed_budgets(conn, uid, cur_month, accounts, p)


def _month_end(conn, uid, month, d, p):
    """Sample user's habit: save most of income above a threshold, top up cash in low months."""
    s = acc.monthly_series(conn, uid, [month])[0]
    cash = acc.balance_of(conn, uid, "cash", d.isoformat())
    reserve = acc.balance_of(conn, uid, "reserve", d.isoformat())
    surplus = s["cash_income"] - p["threshold"] * 100
    buffer = p["keep"] * 100      # cash kept for day-to-day spending
    if surplus > 0 and cash > buffer:
        amount = min(surplus * 3 // 4, cash - buffer)
        if amount > 0:
            acc.save_reserve_transfer(conn, uid, "deposit", d.isoformat(), amount, "Saving from a good month")
    elif cash < buffer and reserve > 0:
        amount = min(buffer - cash, reserve)
        acc.save_reserve_transfer(conn, uid, "withdraw", d.isoformat(), amount, "Top-up in a low month")


def _ensure_current_month_activity(conn, uid, today, accounts, p):
    month = month_key(today)
    cost = p["cost"]

    def cents(usd):
        return int(round(usd * cost * 100))

    # a payout already received this month, so the dashboard has income on any date
    acc.save_transaction(conn, uid, "income", today.isoformat(), accounts["Gig / Platform Earnings"],
                         p["payout"] * 100, "Gig platform", "Platform payout")
    start = month_bounds(month)[0]
    has_dining = conn.execute(
        "SELECT 1 FROM transactions WHERE user_id=? AND account_id=? AND date>=?",
        (uid, accounts["Dining & Entertainment"], start)).fetchone()
    if not has_dining:
        acc.save_transaction(conn, uid, "expense", today.isoformat(), accounts["Dining & Entertainment"],
                             cents(64.50), "Restaurant", "Dinner with friends")
    acc.save_transaction(conn, uid, "expense", today.isoformat(), accounts["Shopping"],
                         cents(42), "Online store", "Headphones")
    if p["invoices_now"]:
        unit = p["sizes"][-1]
        # an outstanding invoice issued today (shows up as receivable, not cash)
        acc.save_invoice(conn, uid, "Orbit Labs", "Monthly retainer", today.isoformat(),
                         (today + timedelta(days=14)).isoformat(), int(unit * 1.4) * 100)
        # an overdue invoice: work done ~6 weeks ago, client has not paid yet
        acc.save_invoice(conn, uid, "Kite Media", "Project work",
                         (today - timedelta(days=42)).isoformat(), (today - timedelta(days=28)).isoformat(),
                         int(unit * 0.8) * 100)


def _seed_budgets(conn, uid, cur_month, accounts, p):
    cost = p["cost"]
    plan = {"Utilities": 70, "Internet & Phone": 30, "Groceries": 200, "Transport": 50, "Health": 30,
            "Dining & Entertainment": 60, "Shopping": 40, "Education & Courses": 25}
    plan = {name: round(v * (max(cost, 0.5) if name == "Internet & Phone" else cost))
            for name, v in plan.items()}
    if p["rent"]:
        plan["Rent"] = p["rent"]
    if p["software"]:
        plan["Software & Subscriptions"] = round(p["software"] + 5)
    if p["typical"]:
        plan["Platform & Bank Fees"] = round(p["typical"] * 0.07)
    for k in range(-3, 1):
        month = add_months(cur_month, k)
        save_budgets(conn, uid, month, {accounts[n]: int(v * 100) for n, v in plan.items()})
