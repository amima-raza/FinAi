import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from finai import accounting as acc  # noqa: E402
from finai import create_app  # noqa: E402
from finai.db import connect, init_schema  # noqa: E402


@pytest.fixture
def conn(tmp_path):
    """A fresh database with one user and the default chart of accounts."""
    c = connect(str(tmp_path / "test.db"))
    init_schema(c)
    c.execute("INSERT INTO users (name, email, password_hash) VALUES ('Test', 't@example.com', 'x')")
    acc.create_default_accounts(c, 1)
    c.commit()
    yield c
    c.close()


@pytest.fixture
def uid():
    return 1


@pytest.fixture
def app(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "app.db"), "WTF_CSRF": False,
                      "SECRET_KEY": "test"})
    yield app


@pytest.fixture
def client(app):
    return app.test_client()


def account_id(conn, uid, name):
    return conn.execute("SELECT id FROM accounts WHERE user_id=? AND name=?", (uid, name)).fetchone()[0]
