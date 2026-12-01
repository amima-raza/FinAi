"""End-to-end checks: every page loads and the main forms work through the web interface."""
from datetime import date

from finai import accounting as acc
from finai.db import connect


def login_demo(client):
    r = client.post("/demo", follow_redirects=True)
    assert r.status_code == 200
    return r


PAGES = ["/", "/nudges", "/income", "/expenses", "/income/new", "/expense/new", "/invoices/",
         "/invoices/?status=open", "/invoices/?status=overdue", "/invoices/new", "/accounting/",
         "/accounting/journal", "/accounting/trial-balance", "/accounting/balance-sheet", "/forecast/",
         "/forecast/?method=sma&window=4&basis=accrual", "/smoothing/",
         "/smoothing/?baseline=900&start_reserve=100&scenario=1000,200,1200", "/budgets/",
         "/reports/", "/reports/yearly", "/settings/", "/insights/",
         "/reports/export/transactions.csv", "/reports/export/journal.csv",
         "/reports/export/invoices.csv", "/reports/export/monthly.csv"]


def test_login_required(client):
    r = client.get("/")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_all_pages_load_for_demo(client):
    r = login_demo(client)
    assert b"Demo data" in r.data
    for page in PAGES:
        resp = client.get(page)
        assert resp.status_code == 200, page


def test_invoice_and_ledger_pages(client, app):
    login_demo(client)
    db = connect(app.config["DATABASE"])
    inv = db.execute("SELECT id FROM invoices LIMIT 1").fetchone()[0]
    acct = db.execute("SELECT id FROM accounts LIMIT 1").fetchone()[0]
    db.close()
    assert client.get(f"/invoices/{inv}").status_code == 200
    assert client.get(f"/invoices/{inv}/edit").status_code == 200
    assert client.get(f"/accounting/ledger/{acct}").status_code == 200


def test_register_and_full_workflow(client, app):
    today = date.today().isoformat()
    r = client.post("/register", data={"name": "Sara", "email": "sara@example.com", "password": "secret1",
                                       "currency": "USD", "opening_cash": "500", "opening_reserve": "100"},
                    follow_redirects=True)
    assert r.status_code == 200 and b"Welcome" in r.data

    db = connect(app.config["DATABASE"])
    uid = db.execute("SELECT id FROM users WHERE email='sara@example.com'").fetchone()[0]
    gig = db.execute("SELECT id FROM accounts WHERE user_id=? AND name='Gig / Platform Earnings'", (uid,)).fetchone()[0]
    rent = db.execute("SELECT id FROM accounts WHERE user_id=? AND name='Rent'", (uid,)).fetchone()[0]
    db.close()

    # income, expense, invoice, receipt, reserve transfer, budget
    assert client.post("/income/new", data={"date": today, "amount": "250", "account_id": gig}).status_code == 302
    assert client.post("/expense/new", data={"date": today, "amount": "300", "account_id": rent}).status_code == 302
    r = client.post("/invoices/new", data={"client": "Acme", "amount": "400", "issue_date": today, "due_date": today})
    assert r.status_code == 302
    inv_id = int(r.headers["Location"].rstrip("/").split("/")[-1])
    client.post(f"/invoices/{inv_id}/receipt", data={"date": today, "amount": "400", "fee": "20"})
    client.post("/smoothing/transfer", data={"direction": "deposit", "date": today, "amount": "100"})
    month = today[:7]
    client.post("/budgets/save", data={"month": month, f"budget_{rent}": "350"})
    # invalid input is rejected with a message, not a crash
    r = client.post("/expense/new", data={"date": today, "amount": "abc", "account_id": rent}, follow_redirects=True)
    assert r.status_code == 200 and b"not a valid amount" in r.data
    r = client.post("/budgets/save", data={"month": month, f"budget_{rent}": "xyz"}, follow_redirects=True)
    assert r.status_code == 200

    db = connect(app.config["DATABASE"])
    # cash: 500 + 250 - 300 + (400 - 20) - 100 = 730
    assert acc.balance_of(db, uid, "cash") == 73000
    assert acc.balance_of(db, uid, "reserve") == 20000
    assert acc.balance_of(db, uid, "ar") == 0
    assert acc.check_integrity(db, uid) == []
    db.close()
    for page in PAGES:
        assert client.get(page).status_code == 200, page


def test_dataset_summary_is_present_and_sane():
    from finai.routes.insights import load_stats
    stats = load_stats()
    assert stats["oli"]["months"] == len(stats["oli"]["values"]) == 99
    assert {t["method"] for t in stats["oli"]["tests"]} == {"sma", "ema", "naive"}
    assert stats["bls"]["expenditure"] == {"all": 81905.0, "self": 116437.0}


def test_csrf_protection(tmp_path):
    from finai import create_app
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "c.db"), "SECRET_KEY": "x"})
    c = app.test_client()
    assert c.post("/login", data={"email": "a", "password": "b"}).status_code == 400


def test_user_cannot_see_other_users_data(client, app):
    login_demo(client)
    db = connect(app.config["DATABASE"])
    inv = db.execute("SELECT id FROM invoices LIMIT 1").fetchone()[0]
    db.close()
    client.post("/logout")
    client.post("/register", data={"name": "B", "email": "b@example.com", "password": "secret1"})
    assert client.get(f"/invoices/{inv}").status_code == 404
