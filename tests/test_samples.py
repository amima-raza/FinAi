"""Sample (demo) users: all can log in, books are correct, data stays separate."""
import pytest

from finai import accounting as acc
from finai import create_app
from finai.db import connect
from finai.demo_data import PROFILES, ensure_demo_users


@pytest.fixture
def seeded(tmp_path):
    app = create_app({"TESTING": True, "SEED_DEMO": True, "DATABASE": str(tmp_path / "s.db"),
                      "WTF_CSRF": False, "SECRET_KEY": "x"})
    return app


@pytest.mark.parametrize("profile", PROFILES, ids=[p["email"] for p in PROFILES])
def test_sample_user_can_log_in_and_books_balance(seeded, profile):
    client = seeded.test_client()
    r = client.post("/login", data={"email": profile["email"], "password": profile["password"]})
    assert r.status_code == 302 and "/login" not in r.headers["Location"]
    for page in ["/", "/invoices/", "/forecast/", "/smoothing/", "/budgets/", "/reports/", "/insights/"]:
        assert client.get(page).status_code == 200, page
    conn = connect(seeded.config["DATABASE"])
    uid = conn.execute("SELECT id FROM users WHERE email=?", (profile["email"],)).fetchone()[0]
    assert acc.check_integrity(conn, uid) == []
    assert acc.balance_of(conn, uid, "cash") > 0
    assert acc.balance_of(conn, uid, "reserve") >= 0
    conn.close()


def test_seeding_never_touches_existing_accounts_and_reset_is_per_user(seeded):
    conn = connect(seeded.config["DATABASE"])

    def ids():
        return {r["email"]: r["id"] for r in conn.execute("SELECT id, email FROM users")}

    before = ids()
    ensure_demo_users(conn)                       # running again changes nothing
    assert ids() == before
    client = seeded.test_client()
    client.post("/login", data={"email": "bilal@example.com", "password": "Bilal@123"})
    assert client.post("/settings/reset-demo").status_code == 302
    after = ids()
    assert after["bilal@example.com"] != before["bilal@example.com"]
    assert {k: v for k, v in after.items() if k != "bilal@example.com"} == \
           {k: v for k, v in before.items() if k != "bilal@example.com"}
    conn.close()
