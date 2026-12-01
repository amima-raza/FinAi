"""Accounting correctness: double-entry, cash vs accrual, no double counting, reserves."""
import pytest

from finai import accounting as acc
from tests.conftest import account_id


def journal_is_balanced(conn, uid):
    rows = conn.execute(
        "SELECT e.id, SUM(l.debit_cents) d, SUM(l.credit_cents) c FROM journal_entries e "
        "JOIN journal_lines l ON l.journal_id=e.id WHERE e.user_id=? GROUP BY e.id", (uid,)).fetchall()
    return all(r["d"] == r["c"] for r in rows)


def test_unbalanced_entry_is_rejected(conn, uid):
    cash = acc.system_account(conn, uid, "cash")
    rev = acc.system_account(conn, uid, "revenue")
    with pytest.raises(acc.AccountingError):
        acc.post_journal(conn, uid, "2026-01-01", "bad", [(cash, 100, 0), (rev, 0, 90)], "test")
    with pytest.raises(acc.AccountingError):
        acc.post_journal(conn, uid, "2026-01-01", "one line", [(cash, 100, 0)], "test")


def test_expense_posts_debit_expense_credit_cash(conn, uid):
    acc.set_opening_balances(conn, uid, 100000, 0, "2026-01-01")
    rent = account_id(conn, uid, "Rent")
    acc.save_transaction(conn, uid, "expense", "2026-01-05", rent, 35000, "Landlord", "Rent")
    assert acc.balance_of(conn, uid, "cash") == 65000
    assert acc.account_balance(conn, uid, rent) == 35000
    assert journal_is_balanced(conn, uid)


def test_invoice_then_payment_counts_income_once(conn, uid):
    inv = acc.save_invoice(conn, uid, "Client A", "Logo", "2026-01-20", "2026-02-03", 50000)
    # January: earned (accrual) but not received (cash)
    jan_acc = acc.income_statement(conn, uid, "2026-01-01", "2026-01-31", "accrual")
    jan_cash = acc.income_statement(conn, uid, "2026-01-01", "2026-01-31", "cash")
    assert jan_acc["total_income"] == 50000
    assert jan_cash["total_income"] == 0
    assert acc.balance_of(conn, uid, "ar") == 50000

    acc.add_receipt(conn, uid, inv, "2026-02-10", 50000)
    feb_acc = acc.income_statement(conn, uid, "2026-02-01", "2026-02-28", "accrual")
    feb_cash = acc.income_statement(conn, uid, "2026-02-01", "2026-02-28", "cash")
    assert feb_acc["total_income"] == 0          # NOT counted again on accrual basis
    assert feb_cash["total_income"] == 50000     # counted when received on cash basis
    assert acc.balance_of(conn, uid, "ar") == 0
    assert acc.balance_of(conn, uid, "cash") == 50000

    # Over the whole period both bases agree: income counted exactly once
    whole_acc = acc.income_statement(conn, uid, "2026-01-01", "2026-12-31", "accrual")
    whole_cash = acc.income_statement(conn, uid, "2026-01-01", "2026-12-31", "cash")
    assert whole_acc["total_income"] == whole_cash["total_income"] == 50000
    assert journal_is_balanced(conn, uid)


def test_partial_payment_with_platform_fee(conn, uid):
    inv = acc.save_invoice(conn, uid, "Client B", "", "2026-03-01", "2026-03-15", 100000)
    acc.add_receipt(conn, uid, inv, "2026-03-05", 40000, fee_cents=4000)
    assert acc.balance_of(conn, uid, "cash") == 36000            # 400 - 40 fee
    assert acc.balance_of(conn, uid, "fees") == 4000             # fee is an expense
    assert acc.balance_of(conn, uid, "ar") == 60000              # 600 still owed
    inv_row = [i for i in acc.list_invoices(conn, uid) if i["id"] == inv][0]
    assert inv_row["outstanding"] == 60000
    with pytest.raises(acc.AccountingError):                     # cannot receive more than owed
        acc.add_receipt(conn, uid, inv, "2026-03-20", 60001)
    with pytest.raises(acc.AccountingError):                     # cannot reduce below received
        acc.save_invoice(conn, uid, "Client B", "", "2026-03-01", "2026-03-15", 30000, invoice_id=inv)
    assert journal_is_balanced(conn, uid)


def test_reserve_transfer_is_not_an_expense(conn, uid):
    acc.set_opening_balances(conn, uid, 100000, 0, "2026-01-01")
    acc.save_reserve_transfer(conn, uid, "deposit", "2026-01-10", 30000)
    stmt = acc.income_statement(conn, uid, "2026-01-01", "2026-01-31", "cash")
    assert stmt["total_expenses"] == 0
    assert acc.balance_of(conn, uid, "cash") == 70000
    assert acc.balance_of(conn, uid, "reserve") == 30000
    bs = acc.balance_sheet(conn, uid)
    assert bs["total_assets"] == 100000 and bs["balanced"]       # total assets unchanged
    series = acc.monthly_series(conn, uid, ["2026-01"])[0]
    assert series["expenses"] == 0 and series["saved"] == 30000


def test_cannot_overdraw_reserve_or_cash(conn, uid):
    acc.set_opening_balances(conn, uid, 10000, 5000, "2026-01-01")
    with pytest.raises(acc.AccountingError):
        acc.save_reserve_transfer(conn, uid, "withdraw", "2026-01-05", 5001)
    with pytest.raises(acc.AccountingError):
        acc.save_reserve_transfer(conn, uid, "deposit", "2026-01-05", 10001)
    # back-dated withdrawal that would make a LATER balance negative is rejected
    acc.save_reserve_transfer(conn, uid, "withdraw", "2026-02-01", 5000)
    with pytest.raises(acc.AccountingError):
        acc.save_reserve_transfer(conn, uid, "withdraw", "2026-01-15", 1)


def test_backdated_withdrawal_checks_balance_on_that_date(conn, uid):
    acc.set_opening_balances(conn, uid, 50000, 1000, "2026-01-01")
    acc.save_reserve_transfer(conn, uid, "deposit", "2026-03-01", 40000)
    # On 2026-02-01 the reserve held only 10.00, even though it is 410.00 later.
    with pytest.raises(acc.AccountingError):
        acc.save_reserve_transfer(conn, uid, "withdraw", "2026-02-01", 2000)
    acc.save_reserve_transfer(conn, uid, "withdraw", "2026-02-01", 1000)


def test_write_off_is_accrual_expense_only(conn, uid):
    inv = acc.save_invoice(conn, uid, "Bad payer", "", "2026-01-10", "2026-01-24", 20000)
    acc.write_off_invoice(conn, uid, inv, "2026-04-01")
    assert acc.balance_of(conn, uid, "ar") == 0
    accr = acc.income_statement(conn, uid, "2026-04-01", "2026-04-30", "accrual")
    cash = acc.income_statement(conn, uid, "2026-04-01", "2026-04-30", "cash")
    assert accr["total_expenses"] == 20000
    assert cash["total_expenses"] == 0
    with pytest.raises(acc.AccountingError):
        acc.add_receipt(conn, uid, inv, "2026-04-02", 100)
    acc.restore_invoice(conn, uid, inv)
    assert acc.balance_of(conn, uid, "ar") == 20000


def test_edit_and_delete_keep_books_consistent(conn, uid):
    acc.set_opening_balances(conn, uid, 50000, 0, "2026-01-01")
    groceries = account_id(conn, uid, "Groceries")
    tx = acc.save_transaction(conn, uid, "expense", "2026-01-03", groceries, 4000)
    acc.save_transaction(conn, uid, "expense", "2026-01-03", groceries, 5500, tx_id=tx)
    assert acc.balance_of(conn, uid, "cash") == 44500
    assert conn.execute("SELECT COUNT(*) FROM journal_entries WHERE source_type='expense'").fetchone()[0] == 1
    acc.delete_transaction(conn, uid, tx)
    assert acc.balance_of(conn, uid, "cash") == 50000

    inv = acc.save_invoice(conn, uid, "C", "", "2026-01-05", "2026-01-20", 10000)
    acc.add_receipt(conn, uid, inv, "2026-01-06", 10000)
    acc.delete_invoice(conn, uid, inv)
    assert acc.balance_of(conn, uid, "ar") == 0
    assert acc.balance_of(conn, uid, "cash") == 50000
    assert acc.check_integrity(conn, uid) == []


def test_wrong_category_type_rejected(conn, uid):
    rent = account_id(conn, uid, "Rent")
    with pytest.raises(acc.AccountingError):
        acc.save_transaction(conn, uid, "income", "2026-01-01", rent, 100)


def test_trial_balance_and_balance_sheet(conn, uid):
    acc.set_opening_balances(conn, uid, 30000, 10000, "2026-01-01")
    inv = acc.save_invoice(conn, uid, "C", "", "2026-01-05", "2026-01-20", 80000)
    acc.add_receipt(conn, uid, inv, "2026-01-25", 50000, 2500)
    acc.save_transaction(conn, uid, "expense", "2026-01-26", account_id(conn, uid, "Rent"), 35000)
    acc.save_reserve_transfer(conn, uid, "deposit", "2026-01-27", 10000)
    tb = acc.trial_balance(conn, uid, "2026-12-31")
    assert tb["balanced"] and tb["total_debit"] == tb["total_credit"]
    bs = acc.balance_sheet(conn, uid, "2026-12-31")
    assert bs["balanced"]
    # assets: cash 300+475-350-100 = 325, reserve 200, AR 300 -> 825
    assert bs["total_assets"] == 82500
    assert acc.check_integrity(conn, uid) == []


def test_demo_data_books_are_consistent(conn):
    from finai.demo_data import create_demo_user
    uid = create_demo_user(conn)
    assert acc.check_integrity(conn, uid) == []
    assert journal_is_balanced(conn, uid)
    assert acc.balance_of(conn, uid, "reserve") >= 0
    assert conn.execute("SELECT COUNT(*) FROM invoices WHERE user_id=?", (uid,)).fetchone()[0] > 20
