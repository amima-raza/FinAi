-- FINAI database schema (SQLite)
-- All money amounts are stored as INTEGER CENTS (e.g. $12.34 -> 1234) so that
-- totals never suffer from floating-point rounding errors.

PRAGMA foreign_keys = ON;

-- Small key/value table for internal bookkeeping (for example the sample-account version).
CREATE TABLE IF NOT EXISTS app_meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    name                  TEXT NOT NULL,
    email                 TEXT NOT NULL UNIQUE,
    password_hash         TEXT NOT NULL,
    currency              TEXT NOT NULL DEFAULT 'USD',
    tax_rate_pct          REAL NOT NULL DEFAULT 0,      -- % of income to set aside for tax
    savings_rule_pct      REAL NOT NULL DEFAULT 20,     -- minimum % of income to save
    reserve_target_months REAL NOT NULL DEFAULT 3,      -- emergency fund = N months of essentials
    baseline_income_cents INTEGER,                      -- NULL = calculate automatically
    forecast_method       TEXT NOT NULL DEFAULT 'ema',  -- 'sma' or 'ema'
    forecast_window       INTEGER NOT NULL DEFAULT 3,   -- months used by SMA
    ema_alpha             REAL NOT NULL DEFAULT 0.5,    -- smoothing factor for EMA
    opening_cash_cents    INTEGER NOT NULL DEFAULT 0,
    opening_reserve_cents INTEGER NOT NULL DEFAULT 0,
    opening_date          TEXT,                         -- YYYY-MM-DD
    is_demo               INTEGER NOT NULL DEFAULT 0,
    created_at            TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Chart of accounts. type is one of: asset, liability, equity, income, expense
CREATE TABLE IF NOT EXISTS accounts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    code         TEXT NOT NULL,
    name         TEXT NOT NULL,
    type         TEXT NOT NULL CHECK (type IN ('asset','liability','equity','income','expense')),
    system_key   TEXT,               -- 'cash','reserve','ar','equity','revenue','fees','bad_debt' ...
    is_essential INTEGER NOT NULL DEFAULT 0,   -- for expense accounts (rent, bills...)
    UNIQUE (user_id, code)
);

-- Simple income / expense records (money that moved immediately).
CREATE TABLE IF NOT EXISTS transactions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    date         TEXT NOT NULL,                       -- YYYY-MM-DD
    kind         TEXT NOT NULL CHECK (kind IN ('income','expense')),
    account_id   INTEGER NOT NULL REFERENCES accounts(id),  -- income or expense account
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    party        TEXT,                                -- client or payee
    description  TEXT,
    is_sample    INTEGER NOT NULL DEFAULT 0,           -- 1 = optional sample data
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Invoices = income EARNED but not necessarily received yet (accrual basis).
CREATE TABLE IF NOT EXISTS invoices (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    number       TEXT NOT NULL,
    client       TEXT NOT NULL,
    description  TEXT,
    issue_date   TEXT NOT NULL,
    due_date     TEXT NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    written_off  INTEGER NOT NULL DEFAULT 0,
    written_off_date TEXT,
    is_sample    INTEGER NOT NULL DEFAULT 0,
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Receipts = cash actually received against an invoice (full or partial).
-- amount_cents = the part of the invoice settled (gross)
-- fee_cents    = platform / bank fee deducted, so cash received = amount - fee
CREATE TABLE IF NOT EXISTS receipts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    invoice_id   INTEGER NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
    date         TEXT NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    fee_cents    INTEGER NOT NULL DEFAULT 0 CHECK (fee_cents >= 0),
    method       TEXT,
    is_sample    INTEGER NOT NULL DEFAULT 0,
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Transfers between spending cash and the reserve (savings) fund.
-- These are NOT expenses: money only moves from one asset to another.
CREATE TABLE IF NOT EXISTS reserve_transfers (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    date         TEXT NOT NULL,
    direction    TEXT NOT NULL CHECK (direction IN ('deposit','withdraw')),
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    note         TEXT,
    is_sample    INTEGER NOT NULL DEFAULT 0,
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Monthly budget per expense account. period = 'YYYY-MM'
CREATE TABLE IF NOT EXISTS budgets (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    account_id   INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    period       TEXT NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (amount_cents >= 0),
    is_sample    INTEGER NOT NULL DEFAULT 0,
    UNIQUE (user_id, account_id, period)
);

-- Double-entry journal. Every business record above creates exactly one
-- journal entry whose lines must balance (total debit = total credit).
CREATE TABLE IF NOT EXISTS journal_entries (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    date         TEXT NOT NULL,
    description  TEXT NOT NULL,
    source_type  TEXT NOT NULL,   -- opening, income, expense, invoice, receipt, reserve, writeoff
    source_id    INTEGER,
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS journal_lines (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    journal_id   INTEGER NOT NULL REFERENCES journal_entries(id) ON DELETE CASCADE,
    account_id   INTEGER NOT NULL REFERENCES accounts(id),
    debit_cents  INTEGER NOT NULL DEFAULT 0 CHECK (debit_cents >= 0),
    credit_cents INTEGER NOT NULL DEFAULT 0 CHECK (credit_cents >= 0),
    CHECK ((debit_cents = 0) <> (credit_cents = 0))  -- exactly one side is used
);

-- Saved forecasts, so they can later be compared with what really happened.
CREATE TABLE IF NOT EXISTS forecasts (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    period          TEXT NOT NULL,          -- month being predicted, YYYY-MM
    method          TEXT NOT NULL,          -- 'sma' or 'ema'
    basis           TEXT NOT NULL,          -- 'cash' or 'accrual'
    predicted_cents INTEGER NOT NULL,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (user_id, period, method, basis)
);

CREATE INDEX IF NOT EXISTS ix_tx_user_date ON transactions(user_id, date);
CREATE INDEX IF NOT EXISTS ix_je_user_date ON journal_entries(user_id, date);
CREATE INDEX IF NOT EXISTS ix_je_source ON journal_entries(user_id, source_type, source_id);
CREATE INDEX IF NOT EXISTS ix_jl_journal ON journal_lines(journal_id);
CREATE INDEX IF NOT EXISTS ix_jl_account ON journal_lines(account_id);
CREATE INDEX IF NOT EXISTS ix_receipts_invoice ON receipts(invoice_id);
