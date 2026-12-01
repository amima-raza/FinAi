"""New-user onboarding, optional sample data, persistence and the five sample situations."""
import pytest

from finai import accounting as acc
from finai import create_app, planner
from finai.db import connect
from finai.forecasting import coefficient_of_variation

EMAILS = {"stable": "nadia@example.com", "irregular": "demo@finai.app", "high": "bilal@example.com",
          "low": "hamza@example.com", "invoices": "zainab@example.com"}


@pytest.fixture
def seeded(tmp_path):
    return create_app({"TESTING": True, "SEED_DEMO": True, "DATABASE": str(tmp_path / "s.db"),
                       "WTF_CSRF": False, "SECRET_KEY": "x"})


def uid_of(conn, email):
    return conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()[0]


def register(client, email="new@example.com"):
    return client.post("/register", data={"name": "New Person", "email": email, "password": "secret1"},
                       follow_redirects=True)


# ---------------------------------------------------------------- new users
def test_new_user_starts_empty_and_independent(seeded):
    c = seeded.test_client()
    r = register(c)
    assert b"Getting started" in r.data and b"Needed" in r.data and b"Optional" in r.data
    dash = c.get("/").get_data(as_text=True)
    assert "Welcome to FINAI" in dash and "Safe to spend" not in dash       # no misleading figures
    db = connect(seeded.config["DATABASE"])
    uid = uid_of(db, "new@example.com")
    for table in ("transactions", "invoices", "receipts", "reserve_transfers", "budgets", "journal_entries"):
        assert db.execute(f"SELECT COUNT(*) FROM {table} WHERE user_id=?", (uid,)).fetchone()[0] == 0
    assert db.execute("SELECT is_demo FROM users WHERE id=?", (uid,)).fetchone()[0] == 0
    db.close()


def test_optional_fields_can_be_left_empty(seeded):
    r = seeded.test_client().post("/register", data={"name": "A", "email": "a@example.com", "password": "secret1"})
    assert r.status_code == 302


def test_sample_data_can_be_loaded_and_removed_without_touching_own_records(seeded):
    c = seeded.test_client()
    register(c)
    db = connect(seeded.config["DATABASE"])
    uid = uid_of(db, "new@example.com")
    opening_before = tuple(db.execute("SELECT opening_cash_cents, opening_reserve_cents FROM users WHERE id=?", (uid,)).fetchone())

    assert c.post("/sample/load").status_code == 302
    dash = c.get("/").get_data(as_text=True)
    assert "Safe to spend" in dash and "Sample data" in dash and "Remove sample data" in dash
    assert acc.check_integrity(db, uid) == []
    n_before = db.execute("SELECT COUNT(*) FROM transactions WHERE user_id=?", (uid,)).fetchone()[0]
    assert n_before > 50
    assert db.execute("SELECT COUNT(*) FROM transactions WHERE user_id=? AND is_sample=0", (uid,)).fetchone()[0] == 0
    assert c.post("/sample/load", follow_redirects=True).status_code == 200   # second load is refused, no duplicates
    assert db.execute("SELECT COUNT(*) FROM transactions WHERE user_id=?", (uid,)).fetchone()[0] == n_before

    # the user adds their own records on top of the sample data
    gig = db.execute("SELECT id FROM accounts WHERE user_id=? AND name='Gig / Platform Earnings'", (uid,)).fetchone()[0]
    rent = db.execute("SELECT id FROM accounts WHERE user_id=? AND name='Rent'", (uid,)).fetchone()[0]
    c.post("/income/new", data={"date": "2026-12-01", "amount": "123.45", "account_id": gig, "description": "My real payout"})
    c.post("/expense/new", data={"date": "2026-12-01", "amount": "10", "account_id": rent, "description": "Mine"})

    assert c.post("/sample/remove").status_code == 302
    own = db.execute("SELECT description FROM transactions WHERE user_id=? ORDER BY id", (uid,)).fetchall()
    assert [r[0] for r in own] == ["My real payout", "Mine"]
    for table in ("invoices", "receipts", "reserve_transfers", "budgets"):
        assert db.execute(f"SELECT COUNT(*) FROM {table} WHERE user_id=?", (uid,)).fetchone()[0] == 0
    assert acc.check_integrity(db, uid) == []
    assert tuple(db.execute("SELECT opening_cash_cents, opening_reserve_cents FROM users WHERE id=?", (uid,)).fetchone()) == opening_before
    assert "Remove sample data" not in c.get("/").get_data(as_text=True)
    db.close()


def test_sample_data_refused_when_account_has_records(seeded):
    c = seeded.test_client()
    register(c)
    db = connect(seeded.config["DATABASE"])
    uid = uid_of(db, "new@example.com")
    gig = db.execute("SELECT id FROM accounts WHERE user_id=? AND name='Gig / Platform Earnings'", (uid,)).fetchone()[0]
    c.post("/income/new", data={"date": "2026-12-01", "amount": "50", "account_id": gig})
    c.post("/sample/load")
    assert db.execute("SELECT COUNT(*) FROM transactions WHERE user_id=?", (uid,)).fetchone()[0] == 1
    db.close()


def test_sample_accounts_cannot_load_or_remove_sample_data(seeded):
    c = seeded.test_client()
    c.post("/login", data={"email": EMAILS["high"], "password": "Bilal@123"})
    db = connect(seeded.config["DATABASE"])
    uid = uid_of(db, EMAILS["high"])
    before = db.execute("SELECT COUNT(*) FROM transactions WHERE user_id=?", (uid,)).fetchone()[0]
    c.post("/sample/load")
    c.post("/sample/remove")
    assert db.execute("SELECT COUNT(*) FROM transactions WHERE user_id=?", (uid,)).fetchone()[0] == before
    db.close()


# ------------------------------------------------------- persistence / independence
def test_sample_accounts_persist_across_restart_and_login(seeded):
    db = connect(seeded.config["DATABASE"])

    def snapshot():
        return {r["email"]: (r["id"], db.execute("SELECT COUNT(*) FROM transactions WHERE user_id=?", (r["id"],)).fetchone()[0],
                             db.execute("SELECT COUNT(*) FROM invoices WHERE user_id=?", (r["id"],)).fetchone()[0])
                for r in db.execute("SELECT id, email FROM users WHERE is_demo=1")}

    first = snapshot()
    assert len(first) == 5
    c = seeded.test_client()
    c.post("/login", data={"email": EMAILS["low"], "password": "Hamza@123"})
    c.post("/logout")
    app2 = create_app({"TESTING": True, "SEED_DEMO": True, "DATABASE": seeded.config["DATABASE"],
                       "WTF_CSRF": False, "SECRET_KEY": "x"})     # "restart"
    assert snapshot() == first
    c2 = app2.test_client()
    r = c2.post("/login", data={"email": EMAILS["low"], "password": "Hamza@123"})
    assert r.status_code == 302
    db.close()


def test_sample_accounts_are_independent(seeded):
    db = connect(seeded.config["DATABASE"])
    ids = {k: uid_of(db, e) for k, e in EMAILS.items()}
    counts = {k: db.execute("SELECT COUNT(*) FROM transactions WHERE user_id=?", (i,)).fetchone()[0] for k, i in ids.items()}
    assert len(set(counts.values())) > 1                             # not copies of each other
    c = seeded.test_client()
    c.post("/login", data={"email": EMAILS["stable"], "password": "Nadia@123"})
    acct = db.execute("SELECT id FROM accounts WHERE user_id=? AND name='Groceries'", (ids["stable"],)).fetchone()[0]
    c.post("/expense/new", data={"date": "2026-12-01", "amount": "5", "account_id": acct})
    after = {k: db.execute("SELECT COUNT(*) FROM transactions WHERE user_id=?", (i,)).fetchone()[0] for k, i in ids.items()}
    assert after["stable"] == counts["stable"] + 1
    assert {k: v for k, v in after.items() if k != "stable"} == {k: v for k, v in counts.items() if k != "stable"}
    db.close()


def test_reset_sample_account_restores_original_data(seeded):
    c = seeded.test_client()
    c.post("/login", data={"email": EMAILS["stable"], "password": "Nadia@123"})
    db = connect(seeded.config["DATABASE"])
    uid = uid_of(db, EMAILS["stable"])
    original = db.execute("SELECT COUNT(*) FROM transactions WHERE user_id=?", (uid,)).fetchone()[0]
    acct = db.execute("SELECT id FROM accounts WHERE user_id=? AND name='Groceries'", (uid,)).fetchone()[0]
    c.post("/expense/new", data={"date": "2026-12-01", "amount": "5", "account_id": acct})
    c.post("/settings/reset-demo")
    new_uid = uid_of(db, EMAILS["stable"])
    assert db.execute("SELECT COUNT(*) FROM transactions WHERE user_id=?", (new_uid,)).fetchone()[0] == original
    db.close()


# ------------------------------------------------------- the five situations
def series(db, email):
    uid = uid_of(db, email)
    months = planner.history_months(db, uid)
    return uid, months, acc.monthly_series(db, uid, months)


def test_stable_income_account(seeded):
    db = connect(seeded.config["DATABASE"])
    uid, months, s = series(db, EMAILS["stable"])
    received = [x["cash_income"] for x in s]
    assert len(set(received)) == 1 and received[0] > 0               # same amount every month
    assert all(x["cash_income"] > x["expenses"] for x in s)           # always saves something
    assert acc.balance_of(db, uid, "reserve") > acc.balance_of(db, uid, "reserve", months[0] + "-01")
    db.close()


def test_irregular_income_account(seeded):
    db = connect(seeded.config["DATABASE"])
    _, _, s = series(db, EMAILS["irregular"])
    assert coefficient_of_variation([x["cash_income"] for x in s]) > 0.3
    db.close()


def test_high_income_with_savings_account(seeded):
    db = connect(seeded.config["DATABASE"])
    uid, _, s = series(db, EMAILS["high"])
    plan = planner.current_plan(db, uid)
    assert sum(x["cash_income"] for x in s) > 1.3 * sum(x["expenses"] for x in s)
    assert plan["reserve"] >= plan["reserve_target"] > 0
    assert sum(x["saved"] for x in s) > 0
    db.close()


def test_low_income_high_expense_account(seeded):
    db = connect(seeded.config["DATABASE"])
    uid, _, s = series(db, EMAILS["low"])
    assert sum(x["expenses"] for x in s) > sum(x["cash_income"] for x in s)
    assert sum(1 for x in s if x["expenses"] > x["cash_income"]) >= len(s) // 2
    assert sum(x["withdrawn"] for x in s) > 0                         # drawing on the reserve
    assert planner.current_plan(db, uid)["reserve"] < planner.current_plan(db, uid)["reserve_target"]
    db.close()


def test_invoice_and_pending_payment_account(seeded):
    db = connect(seeded.config["DATABASE"])
    uid, _, s = series(db, EMAILS["invoices"])
    assert sum(x["accrual_income"] for x in s) > sum(x["cash_income"] for x in s)   # earned ahead of cash
    assert acc.balance_of(db, uid, "ar") > 0
    assert acc.list_invoices(db, uid, "overdue") and acc.list_invoices(db, uid, "partial")
    assert acc.list_invoices(db, uid, "written off")
    db.close()


def test_all_dashboard_totals_match_the_stored_records(seeded):
    """Figures on the dashboard come from the same records as the accounting reports."""
    db = connect(seeded.config["DATABASE"])
    for email in EMAILS.values():
        uid = uid_of(db, email)
        assert acc.check_integrity(db, uid) == []
        plan = planner.current_plan(db, uid)
        assert plan["cash"] == acc.balance_of(db, uid, "cash")
        assert plan["reserve"] == acc.balance_of(db, uid, "reserve")
        assert plan["receivables"] == sum(i["outstanding"] for i in acc.list_invoices(db, uid))
        bs = acc.balance_sheet(db, uid, "9999-12-31")
        assert bs["total_assets"] == plan["cash"] + plan["reserve"] + plan["receivables"]
        tb = acc.trial_balance(db, uid, "9999-12-31")
        assert tb["balanced"]
    db.close()


# ---------------------------------------------------------------- interface
INTERNAL = ("class=\"formula\"", "Dr Cash", "Cr Cash", "Dr Reserve", "Dr Accounts", "double-entry", "SMA =", "EMA₀", "std. dev")


@pytest.mark.parametrize("page", ["/", "/income", "/expenses", "/income/new", "/expense/new", "/invoices/", "/invoices/new",
                                  "/budgets/", "/forecast/", "/smoothing/", "/reports/", "/reports/yearly", "/settings/",
                                  "/nudges", "/getting-started", "/accounting/"])
def test_normal_screens_have_no_formulas_or_developer_notes(seeded, page):
    c = seeded.test_client()
    c.post("/login", data={"email": EMAILS["invoices"], "password": "Zainab@123"})
    html = c.get(page).get_data(as_text=True)
    for text in INTERNAL:
        assert text not in html, (page, text)


def test_invoice_page_has_no_journal_notes(seeded):
    c = seeded.test_client()
    c.post("/login", data={"email": EMAILS["invoices"], "password": "Zainab@123"})
    db = connect(seeded.config["DATABASE"])
    inv = db.execute("SELECT id FROM invoices WHERE user_id=? LIMIT 1", (uid_of(db, EMAILS["invoices"]),)).fetchone()[0]
    html = c.get(f"/invoices/{inv}").get_data(as_text=True)
    assert "Journal entries" not in html and "Dr " not in html
    db.close()


# ------------------------------------------------------- sample-account versioning
def test_sample_accounts_rebuilt_only_when_definition_changes(tmp_path):
    cfg = {"TESTING": True, "SEED_DEMO": True, "DATABASE": str(tmp_path / "v.db"), "WTF_CSRF": False, "SECRET_KEY": "x"}
    app = create_app(cfg)
    db = connect(cfg["DATABASE"])
    uid = uid_of(db, EMAILS["low"])
    acct = db.execute("SELECT id FROM accounts WHERE user_id=? AND name='Groceries'", (uid,)).fetchone()[0]
    acc.save_transaction(db, uid, "expense", "2026-12-01", acct, 500, "", "my change")
    db.commit()
    create_app(cfg)                                                       # same version: untouched
    assert db.execute("SELECT COUNT(*) FROM transactions WHERE user_id=? AND description='my change'", (uid,)).fetchone()[0] == 1
    db.execute("UPDATE app_meta SET value='old' WHERE key='demo_version'")
    db.commit()
    create_app(cfg)                                                       # older version: rebuilt once
    new_uid = uid_of(db, EMAILS["low"])
    assert db.execute("SELECT COUNT(*) FROM transactions WHERE user_id=? AND description='my change'", (new_uid,)).fetchone()[0] == 0
    assert db.execute("SELECT COUNT(*) FROM users WHERE is_demo=1").fetchone()[0] == 5
    db.close()


def test_rebuilding_sample_accounts_never_touches_real_users(tmp_path):
    cfg = {"TESTING": True, "SEED_DEMO": True, "DATABASE": str(tmp_path / "r.db"), "WTF_CSRF": False, "SECRET_KEY": "x"}
    app = create_app(cfg)
    c = app.test_client()
    register(c, "real@example.com")
    db = connect(cfg["DATABASE"])
    real = uid_of(db, "real@example.com")
    acct = db.execute("SELECT id FROM accounts WHERE user_id=? AND name='Rent'", (real,)).fetchone()[0]
    acc.save_transaction(db, real, "expense", "2026-12-01", acct, 900, "", "keep me")
    db.execute("UPDATE app_meta SET value='old' WHERE key='demo_version'")
    db.commit()
    create_app(cfg)
    assert uid_of(db, "real@example.com") == real
    assert db.execute("SELECT description FROM transactions WHERE user_id=?", (real,)).fetchone()[0] == "keep me"
    db.close()
