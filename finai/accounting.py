"""
accounting.py - the double-entry bookkeeping engine of FINAI.

KEY IDEA
========
Business records (an expense, an invoice, a receipt, a transfer to savings...)
are stored in their own tables. Every time one is created or changed, this
module (re)creates ONE journal entry for it. The journal is what all reports
(trial balance, balance sheet, cash vs accrual income) are calculated from.

The journal entries used by the app:

  What happened                        Debit                     Credit
  -----------------------------------  ------------------------  -------------------------
  Opening balances                     Cash, Reserve Fund        Opening Balance Equity
  Income received immediately          Cash                      Income account
  Expense paid                         Expense account           Cash
  Invoice issued (income EARNED)       Accounts Receivable       Freelance Income
  Payment received for an invoice      Cash (net of fee)         Accounts Receivable
                                       Platform & Bank Fees(fee)
  Invoice written off (never paid)     Bad Debts                 Accounts Receivable
  Move money into the reserve          Reserve Fund              Cash
  Take money out of the reserve        Cash                      Reserve Fund

Two rules that keep the books correct:
  1. post_journal() refuses any entry where total debit != total credit.
  2. When an invoice is paid we credit Accounts Receivable, NOT income again,
     so the income is counted only once (when it was earned).
"""
from .money import fmt, parse_date, today

# ---------------------------------------------------------------------------
# Chart of accounts
# ---------------------------------------------------------------------------
# (code, name, type, system_key, is_essential)
DEFAULT_ACCOUNTS = [
    ("1000", "Cash & Bank", "asset", "cash", 0),
    ("1100", "Reserve Fund (Savings)", "asset", "reserve", 0),
    ("1200", "Accounts Receivable", "asset", "ar", 0),
    ("3000", "Opening Balance Equity", "equity", "equity", 0),
    ("4000", "Freelance Project Income", "income", "revenue", 0),
    ("4100", "Gig / Platform Earnings", "income", None, 0),
    ("4200", "Other Income", "income", None, 0),
    ("5000", "Rent", "expense", None, 1),
    ("5010", "Utilities", "expense", None, 1),
    ("5020", "Internet & Phone", "expense", None, 1),
    ("5030", "Groceries", "expense", None, 1),
    ("5040", "Transport", "expense", None, 1),
    ("5050", "Health", "expense", None, 1),
    ("5100", "Software & Subscriptions", "expense", None, 0),
    ("5110", "Platform & Bank Fees", "expense", "fees", 0),
    ("5120", "Bad Debts (Unpaid Invoices)", "expense", "bad_debt", 0),
    ("5200", "Dining & Entertainment", "expense", None, 0),
    ("5210", "Shopping", "expense", None, 0),
    ("5220", "Education & Courses", "expense", None, 0),
    ("5290", "Other Expenses", "expense", None, 0),
]

DEBIT_NORMAL = ("asset", "expense")   # balance = debits - credits
# liability, equity, income are credit-normal: balance = credits - debits


class AccountingError(ValueError):
    """Raised when an operation would break accounting rules."""


def create_default_accounts(conn, user_id):
    conn.executemany(
        "INSERT INTO accounts (user_id, code, name, type, system_key, is_essential) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        [(user_id, *a) for a in DEFAULT_ACCOUNTS],
    )


def system_account(conn, user_id, key):
    row = conn.execute(
        "SELECT id FROM accounts WHERE user_id=? AND system_key=?", (user_id, key)
    ).fetchone()
    if row is None:
        raise AccountingError(f"System account '{key}' is missing.")
    return row["id"]


def list_accounts(conn, user_id, types=None):
    sql = "SELECT * FROM accounts WHERE user_id=?"
    args = [user_id]
    if types:
        sql += " AND type IN (%s)" % ",".join("?" * len(types))
        args += list(types)
    return conn.execute(sql + " ORDER BY code", args).fetchall()


def get_account(conn, user_id, account_id):
    row = conn.execute(
        "SELECT * FROM accounts WHERE id=? AND user_id=?", (account_id, user_id)
    ).fetchone()
    if row is None:
        raise AccountingError("Account not found.")
    return row


# ---------------------------------------------------------------------------
# Journal posting
# ---------------------------------------------------------------------------
def post_journal(conn, user_id, date, description, lines, source_type, source_id=None):
    """
    Create a balanced journal entry.

    lines: list of (account_id, debit_cents, credit_cents). Lines with 0/0 are
    skipped. Raises AccountingError if the entry does not balance.
    """
    clean = []
    for account_id, debit, credit in lines:
        debit, credit = int(debit or 0), int(credit or 0)
        if debit < 0 or credit < 0:
            raise AccountingError("Debit and credit amounts must be positive.")
        if debit and credit:
            raise AccountingError("A journal line cannot have both a debit and a credit.")
        if debit or credit:
            clean.append((account_id, debit, credit))

    total_debit = sum(l[1] for l in clean)
    total_credit = sum(l[2] for l in clean)
    if len(clean) < 2:
        raise AccountingError("A journal entry needs at least two lines.")
    if total_debit != total_credit:
        raise AccountingError(
            f"Journal entry does not balance: debit {total_debit} != credit {total_credit}."
        )
    for account_id, _, _ in clean:          # every account must belong to the user
        get_account(conn, user_id, account_id)

    cur = conn.execute(
        "INSERT INTO journal_entries (user_id, date, description, source_type, source_id) "
        "VALUES (?, ?, ?, ?, ?)",
        (user_id, str(date), description, source_type, source_id),
    )
    jid = cur.lastrowid
    conn.executemany(
        "INSERT INTO journal_lines (journal_id, account_id, debit_cents, credit_cents) "
        "VALUES (?, ?, ?, ?)",
        [(jid, a, d, c) for a, d, c in clean],
    )
    return jid


def delete_journal_for(conn, user_id, source_type, source_id):
    conn.execute(
        "DELETE FROM journal_entries WHERE user_id=? AND source_type=? AND source_id=?",
        (user_id, source_type, source_id),
    )


# ---------------------------------------------------------------------------
# Balances
# ---------------------------------------------------------------------------
def account_balance(conn, user_id, account_id, as_of=None):
    """Balance in the account's NATURAL direction (assets positive when debit)."""
    acct = get_account(conn, user_id, account_id)
    sql = (
        "SELECT COALESCE(SUM(l.debit_cents),0) d, COALESCE(SUM(l.credit_cents),0) c "
        "FROM journal_lines l JOIN journal_entries e ON e.id=l.journal_id "
        "WHERE e.user_id=? AND l.account_id=?"
    )
    args = [user_id, account_id]
    if as_of:
        sql += " AND e.date<=?"
        args.append(str(as_of))
    row = conn.execute(sql, args).fetchone()
    if acct["type"] in DEBIT_NORMAL:
        return row["d"] - row["c"]
    return row["c"] - row["d"]


def balance_of(conn, user_id, key, as_of=None):
    return account_balance(conn, user_id, system_account(conn, user_id, key), as_of)


def _min_future_balance(conn, user_id, account_id, from_date):
    """
    Lowest running balance of an asset account on or after from_date.
    Used to make sure a back-dated withdrawal never makes a later balance negative.
    """
    rows = conn.execute(
        "SELECT e.date, SUM(l.debit_cents - l.credit_cents) delta "
        "FROM journal_lines l JOIN journal_entries e ON e.id=l.journal_id "
        "WHERE e.user_id=? AND l.account_id=? GROUP BY e.date ORDER BY e.date",
        (user_id, account_id),
    ).fetchall()
    from_date = str(from_date)
    running = 0
    before = 0               # balance at the end of the day before from_date
    after = []               # end-of-day balances on/after from_date
    has_same_day = False
    for r in rows:
        running += r["delta"]
        if r["date"] < from_date:
            before = running
        else:
            after.append(running)
            has_same_day = has_same_day or r["date"] == from_date
    candidates = after if has_same_day else [before] + after
    return min(candidates)


# ---------------------------------------------------------------------------
# Opening balances
# ---------------------------------------------------------------------------
def set_opening_balances(conn, user_id, cash_cents, reserve_cents, on_date):
    delete_journal_for(conn, user_id, "opening", user_id)
    conn.execute(
        "UPDATE users SET opening_cash_cents=?, opening_reserve_cents=?, opening_date=? WHERE id=?",
        (cash_cents, reserve_cents, str(on_date), user_id),
    )
    total = cash_cents + reserve_cents
    if total > 0:
        post_journal(
            conn, user_id, on_date, "Opening balances",
            [
                (system_account(conn, user_id, "cash"), cash_cents, 0),
                (system_account(conn, user_id, "reserve"), reserve_cents, 0),
                (system_account(conn, user_id, "equity"), 0, total),
            ],
            "opening", user_id,
        )


# ---------------------------------------------------------------------------
# Income & expense transactions (cash moves immediately)
# ---------------------------------------------------------------------------
def save_transaction(conn, user_id, kind, date, account_id, amount_cents,
                     party="", description="", tx_id=None):
    if kind not in ("income", "expense"):
        raise AccountingError("Unknown transaction type.")
    d = parse_date(date)
    if amount_cents <= 0:
        raise AccountingError("Amount must be greater than zero.")
    acct = get_account(conn, user_id, account_id)
    if acct["type"] != kind:
        raise AccountingError(f"Please choose an {kind} category.")
    if acct["system_key"] in ("bad_debt",):
        raise AccountingError("Bad debts are recorded by writing off an invoice.")

    if tx_id is None:
        cur = conn.execute(
            "INSERT INTO transactions (user_id, date, kind, account_id, amount_cents, party, description) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user_id, d.isoformat(), kind, account_id, amount_cents, party, description),
        )
        tx_id = cur.lastrowid
    else:
        _own(conn, "transactions", tx_id, user_id)
        conn.execute(
            "UPDATE transactions SET is_sample=0, date=?, kind=?, account_id=?, amount_cents=?, party=?, description=? "
            "WHERE id=? AND user_id=?",
            (d.isoformat(), kind, account_id, amount_cents, party, description, tx_id, user_id),
        )
        delete_journal_for(conn, user_id, kind, tx_id)

    cash = system_account(conn, user_id, "cash")
    label = description or acct["name"]
    if kind == "income":
        lines = [(cash, amount_cents, 0), (account_id, 0, amount_cents)]
        desc = f"Income received: {label}" + (f" ({party})" if party else "")
    else:
        lines = [(account_id, amount_cents, 0), (cash, 0, amount_cents)]
        desc = f"Expense paid: {label}" + (f" ({party})" if party else "")
    post_journal(conn, user_id, d, desc, lines, kind, tx_id)
    return tx_id


def delete_transaction(conn, user_id, tx_id):
    row = _own(conn, "transactions", tx_id, user_id)
    delete_journal_for(conn, user_id, row["kind"], tx_id)
    conn.execute("DELETE FROM transactions WHERE id=? AND user_id=?", (tx_id, user_id))


# ---------------------------------------------------------------------------
# Invoices & receipts (accrual accounting)
# ---------------------------------------------------------------------------
def next_invoice_number(conn, user_id):
    n = conn.execute("SELECT COUNT(*) FROM invoices WHERE user_id=?", (user_id,)).fetchone()[0]
    while True:
        n += 1
        number = f"INV-{n:04d}"
        if not conn.execute(
            "SELECT 1 FROM invoices WHERE user_id=? AND number=?", (user_id, number)
        ).fetchone():
            return number


def received_on_invoice(conn, invoice_id):
    return conn.execute(
        "SELECT COALESCE(SUM(amount_cents),0) FROM receipts WHERE invoice_id=?", (invoice_id,)
    ).fetchone()[0]


def save_invoice(conn, user_id, client, description, issue_date, due_date,
                 amount_cents, number=None, invoice_id=None):
    issue = parse_date(issue_date)
    due = parse_date(due_date)
    if due < issue:
        raise AccountingError("Due date cannot be before the issue date.")
    if amount_cents <= 0:
        raise AccountingError("Invoice amount must be greater than zero.")
    if not client.strip():
        raise AccountingError("Client name is required.")

    if invoice_id is None:
        number = number or next_invoice_number(conn, user_id)
        cur = conn.execute(
            "INSERT INTO invoices (user_id, number, client, description, issue_date, due_date, amount_cents) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user_id, number, client.strip(), description, issue.isoformat(), due.isoformat(), amount_cents),
        )
        invoice_id = cur.lastrowid
    else:
        inv = _own(conn, "invoices", invoice_id, user_id)
        if inv["written_off"]:
            raise AccountingError("Restore the invoice before editing it.")
        received = received_on_invoice(conn, invoice_id)
        if amount_cents < received:
            raise AccountingError(
                f"Amount cannot be less than what has already been received ({fmt(received)})."
            )
        first_receipt = conn.execute(
            "SELECT MIN(date) FROM receipts WHERE invoice_id=?", (invoice_id,)
        ).fetchone()[0]
        if first_receipt and first_receipt < issue.isoformat():
            raise AccountingError("Issue date cannot be after a payment already received.")
        number = number or inv["number"]
        conn.execute(
            "UPDATE invoices SET is_sample=0, number=?, client=?, description=?, issue_date=?, due_date=?, amount_cents=? "
            "WHERE id=? AND user_id=?",
            (number, client.strip(), description, issue.isoformat(), due.isoformat(),
             amount_cents, invoice_id, user_id),
        )
        delete_journal_for(conn, user_id, "invoice", invoice_id)

    post_journal(
        conn, user_id, issue, f"Invoice {number} issued to {client.strip()} (income earned)",
        [(system_account(conn, user_id, "ar"), amount_cents, 0),
         (system_account(conn, user_id, "revenue"), 0, amount_cents)],
        "invoice", invoice_id,
    )
    return invoice_id


def delete_invoice(conn, user_id, invoice_id):
    _own(conn, "invoices", invoice_id, user_id)
    for r in conn.execute("SELECT id FROM receipts WHERE invoice_id=?", (invoice_id,)).fetchall():
        delete_journal_for(conn, user_id, "receipt", r["id"])
    delete_journal_for(conn, user_id, "invoice", invoice_id)
    delete_journal_for(conn, user_id, "writeoff", invoice_id)
    conn.execute("DELETE FROM receipts WHERE invoice_id=?", (invoice_id,))
    conn.execute("DELETE FROM invoices WHERE id=? AND user_id=?", (invoice_id, user_id))


def add_receipt(conn, user_id, invoice_id, date, amount_cents, fee_cents=0, method=""):
    """Record money received for an invoice. Clears receivable - NOT income again."""
    inv = _own(conn, "invoices", invoice_id, user_id)
    if inv["written_off"]:
        raise AccountingError("This invoice was written off. Restore it before recording a payment.")
    d = parse_date(date)
    if d.isoformat() < inv["issue_date"]:
        raise AccountingError("Payment date cannot be before the invoice issue date.")
    outstanding = inv["amount_cents"] - received_on_invoice(conn, invoice_id)
    if amount_cents <= 0:
        raise AccountingError("Amount must be greater than zero.")
    if amount_cents > outstanding:
        raise AccountingError(f"Amount is more than the outstanding balance ({fmt(outstanding)}).")
    if fee_cents < 0 or fee_cents >= amount_cents:
        raise AccountingError("Fee must be zero or less than the amount received.")

    cur = conn.execute(
        "INSERT INTO receipts (user_id, invoice_id, date, amount_cents, fee_cents, method) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, invoice_id, d.isoformat(), amount_cents, fee_cents, method),
    )
    rid = cur.lastrowid
    post_journal(
        conn, user_id, d, f"Payment received for {inv['number']} from {inv['client']}",
        [
            (system_account(conn, user_id, "cash"), amount_cents - fee_cents, 0),
            (system_account(conn, user_id, "fees"), fee_cents, 0),
            (system_account(conn, user_id, "ar"), 0, amount_cents),
        ],
        "receipt", rid,
    )
    return rid


def delete_receipt(conn, user_id, receipt_id):
    _own(conn, "receipts", receipt_id, user_id)
    delete_journal_for(conn, user_id, "receipt", receipt_id)
    conn.execute("DELETE FROM receipts WHERE id=? AND user_id=?", (receipt_id, user_id))


def write_off_invoice(conn, user_id, invoice_id, date):
    """Client will never pay: remove the receivable and record a bad-debt expense."""
    inv = _own(conn, "invoices", invoice_id, user_id)
    if inv["written_off"]:
        raise AccountingError("Invoice is already written off.")
    d = parse_date(date)
    outstanding = inv["amount_cents"] - received_on_invoice(conn, invoice_id)
    if outstanding <= 0:
        raise AccountingError("Invoice is fully paid - nothing to write off.")
    post_journal(
        conn, user_id, d, f"Invoice {inv['number']} written off (not collectable)",
        [(system_account(conn, user_id, "bad_debt"), outstanding, 0),
         (system_account(conn, user_id, "ar"), 0, outstanding)],
        "writeoff", invoice_id,
    )
    conn.execute(
        "UPDATE invoices SET written_off=1, written_off_date=? WHERE id=?",
        (d.isoformat(), invoice_id),
    )


def restore_invoice(conn, user_id, invoice_id):
    _own(conn, "invoices", invoice_id, user_id)
    delete_journal_for(conn, user_id, "writeoff", invoice_id)
    conn.execute(
        "UPDATE invoices SET written_off=0, written_off_date=NULL WHERE id=?", (invoice_id,)
    )


def invoice_status(inv, received, on_date=None):
    on_date = str(on_date or today())
    if inv["written_off"]:
        return "written off"
    if received >= inv["amount_cents"]:
        return "paid"
    if inv["due_date"] < on_date:
        return "overdue"
    if received > 0:
        return "partial"
    return "unpaid"


def list_invoices(conn, user_id, status=None):
    rows = conn.execute(
        "SELECT i.*, COALESCE((SELECT SUM(amount_cents) FROM receipts r WHERE r.invoice_id=i.id),0) received "
        "FROM invoices i WHERE i.user_id=? ORDER BY i.issue_date DESC, i.id DESC",
        (user_id,),
    ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["outstanding"] = 0 if r["written_off"] else r["amount_cents"] - r["received"]
        d["status"] = invoice_status(r, r["received"])
        if status is None or d["status"] == status or (
            status == "open" and d["status"] in ("unpaid", "partial", "overdue")
        ):
            out.append(d)
    return out


# ---------------------------------------------------------------------------
# Reserve fund transfers (savings, not expenses)
# ---------------------------------------------------------------------------
def save_reserve_transfer(conn, user_id, direction, date, amount_cents, note=""):
    d = parse_date(date)
    if direction not in ("deposit", "withdraw"):
        raise AccountingError("Direction must be deposit or withdraw.")
    if amount_cents <= 0:
        raise AccountingError("Amount must be greater than zero.")
    cash = system_account(conn, user_id, "cash")
    reserve = system_account(conn, user_id, "reserve")
    source = cash if direction == "deposit" else reserve
    available = _min_future_balance(conn, user_id, source, d)
    if amount_cents > available:
        where = "cash" if direction == "deposit" else "reserve fund"
        raise AccountingError(
            f"Not enough money in your {where} on that date (available: {fmt(max(available, 0))})."
        )
    cur = conn.execute(
        "INSERT INTO reserve_transfers (user_id, date, direction, amount_cents, note) VALUES (?, ?, ?, ?, ?)",
        (user_id, d.isoformat(), direction, amount_cents, note),
    )
    tid = cur.lastrowid
    if direction == "deposit":
        lines = [(reserve, amount_cents, 0), (cash, 0, amount_cents)]
        desc = "Transfer to reserve fund (savings)"
    else:
        lines = [(cash, amount_cents, 0), (reserve, 0, amount_cents)]
        desc = "Withdrawal from reserve fund"
    post_journal(conn, user_id, d, desc + (f": {note}" if note else ""), lines, "reserve", tid)
    return tid


def delete_reserve_transfer(conn, user_id, transfer_id):
    row = _own(conn, "reserve_transfers", transfer_id, user_id)
    if row["direction"] == "deposit":
        # Removing a deposit takes money back out of the reserve - check it is still there.
        reserve = system_account(conn, user_id, "reserve")
        if _min_future_balance(conn, user_id, reserve, row["date"]) < row["amount_cents"]:
            raise AccountingError("Cannot delete: that money has since been withdrawn from the reserve.")
    delete_journal_for(conn, user_id, "reserve", transfer_id)
    conn.execute("DELETE FROM reserve_transfers WHERE id=? AND user_id=?", (transfer_id, user_id))


# ---------------------------------------------------------------------------
# Reports built from the journal
# ---------------------------------------------------------------------------
def trial_balance(conn, user_id, as_of=None):
    as_of = str(as_of or today())
    rows = conn.execute(
        "SELECT a.id, a.code, a.name, a.type, "
        "COALESCE(SUM(CASE WHEN e.date<=? THEN l.debit_cents END),0) d, "
        "COALESCE(SUM(CASE WHEN e.date<=? THEN l.credit_cents END),0) c "
        "FROM accounts a LEFT JOIN journal_lines l ON l.account_id=a.id "
        "LEFT JOIN journal_entries e ON e.id=l.journal_id "
        "WHERE a.user_id=? GROUP BY a.id ORDER BY a.code",
        (as_of, as_of, user_id),
    ).fetchall()
    out, total_d, total_c = [], 0, 0
    for r in rows:
        net = r["d"] - r["c"]
        if net == 0 and r["d"] == 0:
            continue
        debit = net if net > 0 else 0
        credit = -net if net < 0 else 0
        total_d += debit
        total_c += credit
        out.append({"id": r["id"], "code": r["code"], "name": r["name"], "type": r["type"],
                    "debit": debit, "credit": credit})
    return {"rows": out, "total_debit": total_d, "total_credit": total_c,
            "balanced": total_d == total_c, "as_of": as_of}


def balance_sheet(conn, user_id, as_of=None):
    tb = trial_balance(conn, user_id, as_of)
    sections = {"asset": [], "liability": [], "equity": []}
    income = expense = 0
    for r in tb["rows"]:
        if r["type"] in DEBIT_NORMAL:
            bal = r["debit"] - r["credit"]
        else:
            bal = r["credit"] - r["debit"]
        if r["type"] == "income":
            income += bal
        elif r["type"] == "expense":
            expense += bal
        else:
            sections[r["type"]].append({"name": r["name"], "code": r["code"], "balance": bal})
    earnings = income - expense
    total_assets = sum(x["balance"] for x in sections["asset"])
    total_liab = sum(x["balance"] for x in sections["liability"])
    total_equity = sum(x["balance"] for x in sections["equity"]) + earnings
    return {
        "as_of": tb["as_of"], "assets": sections["asset"], "liabilities": sections["liability"],
        "equity": sections["equity"], "earnings": earnings,
        "total_assets": total_assets, "total_liabilities": total_liab, "total_equity": total_equity,
        "balanced": total_assets == total_liab + total_equity,
    }


def income_statement(conn, user_id, start, end, basis="accrual"):
    """
    Profit & loss between two dates (inclusive).

    accrual: income when EARNED (credits to income accounts, incl. invoices);
             expenses incl. bad-debt write-offs.
    cash:    income when RECEIVED (direct income + invoice payments received);
             expenses actually paid (write-offs excluded - no cash moved).
    """
    if basis == "accrual":
        rows = conn.execute(
            "SELECT a.name, a.type, SUM(l.credit_cents - l.debit_cents) net "
            "FROM journal_lines l JOIN journal_entries e ON e.id=l.journal_id "
            "JOIN accounts a ON a.id=l.account_id "
            "WHERE e.user_id=? AND e.date BETWEEN ? AND ? AND a.type IN ('income','expense') "
            "GROUP BY a.id ORDER BY a.code",
            (user_id, str(start), str(end)),
        ).fetchall()
        income = [{"name": r["name"], "amount": r["net"]} for r in rows if r["type"] == "income" and r["net"]]
        expenses = [{"name": r["name"], "amount": -r["net"]} for r in rows if r["type"] == "expense" and r["net"]]
    else:
        inc_rows = conn.execute(
            "SELECT a.name, SUM(l.credit_cents - l.debit_cents) net "
            "FROM journal_lines l JOIN journal_entries e ON e.id=l.journal_id "
            "JOIN accounts a ON a.id=l.account_id "
            "WHERE e.user_id=? AND e.date BETWEEN ? AND ? AND e.source_type='income' AND a.type='income' "
            "GROUP BY a.id ORDER BY a.code",
            (user_id, str(start), str(end)),
        ).fetchall()
        income = [{"name": r["name"], "amount": r["net"]} for r in inc_rows if r["net"]]
        collected = conn.execute(
            "SELECT COALESCE(SUM(l.credit_cents),0) FROM journal_lines l "
            "JOIN journal_entries e ON e.id=l.journal_id JOIN accounts a ON a.id=l.account_id "
            "WHERE e.user_id=? AND e.date BETWEEN ? AND ? AND e.source_type='receipt' AND a.system_key='ar'",
            (user_id, str(start), str(end)),
        ).fetchone()[0]
        if collected:
            income.append({"name": "Invoice payments received", "amount": collected})
        exp_rows = conn.execute(
            "SELECT a.name, SUM(l.debit_cents - l.credit_cents) net "
            "FROM journal_lines l JOIN journal_entries e ON e.id=l.journal_id "
            "JOIN accounts a ON a.id=l.account_id "
            "WHERE e.user_id=? AND e.date BETWEEN ? AND ? AND a.type='expense' AND e.source_type!='writeoff' "
            "GROUP BY a.id ORDER BY a.code",
            (user_id, str(start), str(end)),
        ).fetchall()
        expenses = [{"name": r["name"], "amount": r["net"]} for r in exp_rows if r["net"]]
    total_income = sum(i["amount"] for i in income)
    total_exp = sum(e["amount"] for e in expenses)
    return {"basis": basis, "start": str(start), "end": str(end), "income": income,
            "expenses": expenses, "total_income": total_income, "total_expenses": total_exp,
            "net": total_income - total_exp}


def monthly_series(conn, user_id, months):
    """
    For each month key in `months` return a dict with:
      cash_income     - money received (direct income + invoice payments, gross)
      accrual_income  - income earned (direct income + invoices issued)
      expenses        - expenses paid in cash (excludes write-offs)
      essential       - part of expenses in 'essential' categories
      saved / withdrawn - transfers into / out of the reserve fund
    """
    if not months:
        return []
    start, end = months[0] + "-01", months[-1] + "-31"
    data = {m: {"month": m, "cash_income": 0, "accrual_income": 0, "expenses": 0,
                "essential": 0, "saved": 0, "withdrawn": 0} for m in months}

    def add(rows, field):
        for r in rows:
            if r["m"] in data:
                data[r["m"]][field] += r["v"] or 0

    base = ("FROM journal_lines l JOIN journal_entries e ON e.id=l.journal_id "
            "JOIN accounts a ON a.id=l.account_id WHERE e.user_id=? AND e.date BETWEEN ? AND ? ")
    args = (user_id, start, end)
    add(conn.execute("SELECT substr(e.date,1,7) m, SUM(l.credit_cents-l.debit_cents) v " + base +
                     "AND a.type='income' GROUP BY m", args), "accrual_income")
    add(conn.execute("SELECT substr(e.date,1,7) m, SUM(l.credit_cents-l.debit_cents) v " + base +
                     "AND a.type='income' AND e.source_type='income' GROUP BY m", args), "cash_income")
    add(conn.execute("SELECT substr(e.date,1,7) m, SUM(l.credit_cents) v " + base +
                     "AND a.system_key='ar' AND e.source_type='receipt' GROUP BY m", args), "cash_income")
    add(conn.execute("SELECT substr(e.date,1,7) m, SUM(l.debit_cents-l.credit_cents) v " + base +
                     "AND a.type='expense' AND e.source_type!='writeoff' GROUP BY m", args), "expenses")
    add(conn.execute("SELECT substr(e.date,1,7) m, SUM(l.debit_cents-l.credit_cents) v " + base +
                     "AND a.type='expense' AND a.is_essential=1 GROUP BY m", args), "essential")
    add(conn.execute("SELECT substr(e.date,1,7) m, SUM(l.debit_cents) v " + base +
                     "AND a.system_key='reserve' AND e.source_type='reserve' GROUP BY m", args), "saved")
    add(conn.execute("SELECT substr(e.date,1,7) m, SUM(l.credit_cents) v " + base +
                     "AND a.system_key='reserve' AND e.source_type='reserve' GROUP BY m", args), "withdrawn")
    return [data[m] for m in months]


def spending_by_account(conn, user_id, start, end):
    """Cash-basis expenses per expense account between two dates: {account_id: cents}."""
    rows = conn.execute(
        "SELECT l.account_id, SUM(l.debit_cents - l.credit_cents) v "
        "FROM journal_lines l JOIN journal_entries e ON e.id=l.journal_id "
        "JOIN accounts a ON a.id=l.account_id "
        "WHERE e.user_id=? AND e.date BETWEEN ? AND ? AND a.type='expense' AND e.source_type!='writeoff' "
        "GROUP BY l.account_id",
        (user_id, str(start), str(end)),
    ).fetchall()
    return {r["account_id"]: r["v"] for r in rows}


def journal_listing(conn, user_id, start=None, end=None, account_id=None, limit=500):
    sql = "SELECT * FROM journal_entries e WHERE e.user_id=?"
    args = [user_id]
    if start:
        sql += " AND e.date>=?"
        args.append(str(start))
    if end:
        sql += " AND e.date<=?"
        args.append(str(end))
    if account_id:
        sql += " AND EXISTS (SELECT 1 FROM journal_lines x WHERE x.journal_id=e.id AND x.account_id=?)"
        args.append(account_id)
    sql += " ORDER BY e.date DESC, e.id DESC LIMIT ?"
    args.append(limit)
    entries = [dict(e) for e in conn.execute(sql, args).fetchall()]
    for e in entries:
        e["lines"] = [dict(l) for l in conn.execute(
            "SELECT l.*, a.code, a.name FROM journal_lines l JOIN accounts a ON a.id=l.account_id "
            "WHERE l.journal_id=? ORDER BY l.debit_cents DESC, l.id", (e["id"],)).fetchall()]
        e["total"] = sum(l["debit_cents"] for l in e["lines"])
    return entries


def ledger(conn, user_id, account_id):
    """All lines of one account with a running balance (natural direction)."""
    acct = get_account(conn, user_id, account_id)
    rows = conn.execute(
        "SELECT e.date, e.description, e.source_type, l.debit_cents, l.credit_cents "
        "FROM journal_lines l JOIN journal_entries e ON e.id=l.journal_id "
        "WHERE e.user_id=? AND l.account_id=? ORDER BY e.date, e.id",
        (user_id, account_id),
    ).fetchall()
    running, out = 0, []
    sign = 1 if acct["type"] in DEBIT_NORMAL else -1
    for r in rows:
        running += sign * (r["debit_cents"] - r["credit_cents"])
        out.append({**dict(r), "balance": running})
    return acct, out


def check_integrity(conn, user_id):
    """Return a list of problems (empty list = books are consistent)."""
    problems = []
    bad = conn.execute(
        "SELECT e.id, SUM(l.debit_cents) d, SUM(l.credit_cents) c FROM journal_entries e "
        "JOIN journal_lines l ON l.journal_id=e.id WHERE e.user_id=? GROUP BY e.id HAVING d != c",
        (user_id,),
    ).fetchall()
    for b in bad:
        problems.append(f"Journal entry #{b['id']} is unbalanced ({b['d']} vs {b['c']}).")
    tb = trial_balance(conn, user_id, "9999-12-31")
    if not tb["balanced"]:
        problems.append("Trial balance does not balance.")
    bs = balance_sheet(conn, user_id, "9999-12-31")
    if not bs["balanced"]:
        problems.append("Balance sheet equation (Assets = Liabilities + Equity) fails.")
    ar = balance_of(conn, user_id, "ar")
    open_total = sum(i["outstanding"] for i in list_invoices(conn, user_id))
    if ar != open_total:
        problems.append(f"Accounts receivable ({ar}) does not match open invoices ({open_total}).")
    return problems


def _own(conn, table, row_id, user_id):
    row = conn.execute(f"SELECT * FROM {table} WHERE id=? AND user_id=?", (row_id, user_id)).fetchone()
    if row is None:
        raise AccountingError("Record not found.")
    return row
