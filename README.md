# FINAI – Freelancer Income Smoother & Budget Predictor

A web application that helps freelancers and gig workers (Fiverr, Upwork, delivery riders, …) manage
**irregular income**: it keeps proper double-entry books, separates money *earned* from money *received*,
forecasts income, smooths high and low months with a reserve fund, controls budgets and gives friendly nudges.

Built for the UIT University Accounting & Finance project *"FinAI: Freelancer Income Smoother & Budget Predictor"*.

> **Data honesty.** The demo account contains **synthetic** (made-up) data, clearly labelled in the app.
> Forecast accuracy shown in the app is measured only on the history it is computed from - it is **not**
> evidence of real-world accuracy.

---

## Documentation

| File | Who it is for |
|---|---|
| [`FINAI_NEW_USER_GUIDE.md`](FINAI_NEW_USER_GUIDE.md) | A new user: what to enter and how to use each feature, step by step |
| [`FINAI_FUNCTIONAL_DOCUMENTATION.md`](FINAI_FUNCTIONAL_DOCUMENTATION.md) | Anyone who wants to understand every module and how they connect, for example to present the project |

## 1. Features

| Module | What it does | Accounting / finance concept |
|---|---|---|
| **Dashboard** | Safe-to-spend, cash, reserve, income received vs earned, 12-month chart, budgets, forecast, nudges; a clean welcome screen for empty accounts | Financial reporting |
| **Income** | Record money received straight away (platform payouts, cash jobs) | Cash accounting |
| **Invoices** | Record work billed to clients, partial payments, platform fees, write-offs | Accrual accounting, accounts receivable |
| **Expenses** | Record and categorise spending (essential vs flexible) | Transaction classification |
| **Accounting** | Cash-basis vs accrual-basis income statements, integrity check | Cash vs accrual |
| **Journal & Ledger** | Every transaction as debit/credit lines; ledger per account with running balance | Double-entry bookkeeping |
| **Trial balance / Balance sheet** | Proves Debits = Credits and Assets = Liabilities + Equity | Accounting equation |
| **Income forecast** | SMA and EMA forecasts, walk-forward backtest vs a naive benchmark, saved forecasts vs actual | Time-series forecasting |
| **Income smoothing** | 6-step allocation plan, reserve transfers, simulation on your history, what-if scenarios | Working capital & reserve management |
| **Budgets** | Monthly budgets per category, variance, near/over alerts, copy last month | Budgetary control, variance analysis |
| **Nudges & tips** | Supportive reminders (budget limits, reserve health, good months, overdue invoices, forecast gaps) | Behavioural finance |
| **Reports** | Monthly report, 12-month summary, print/PDF, CSV exports for Excel or an accountant | Financial reporting |
| **Getting started** | Setup checklist for new users, and optional sample data that can be removed again | Onboarding |
| **Data & insights** | Real BLS spending benchmark for self-employed households; SMA/EMA tested on the real Online Labour Index | Research data |

## 2. Technology

Python 3 + **Flask** · HTML/CSS/JavaScript · **Bootstrap 5** · **SQLite** · **Chart.js** · openpyxl (only to read the BLS spreadsheet once) · pytest.
No Docker, no React, no machine-learning libraries. Bootstrap, Bootstrap Icons and Chart.js are stored inside the
project (`finai/static/vendor`), so the app also works **offline** during a presentation.
The server uses very little memory and runs fine on a 4 GB RAM laptop.

---

## 3. Installation (Windows 10)

1. Install **Python 3.10 or newer** from <https://www.python.org/downloads/> (tick **"Add python.exe to PATH"**).
2. Open the project folder and **double-click `install.bat`**.
   It creates a private environment in `.venv` and installs Flask, openpyxl and pytest into it. Nothing is installed system-wide.

## 4. Running the app

1. **Double-click `run.bat`.** Wait a moment; your browser opens <http://127.0.0.1:5000> automatically.
2. Log in with one of the sample accounts below, or click **Create an account**.
3. To stop the app, close the black console window (or press `CTRL + C` in it).

Run only **one** FINAI window at a time. If one is already running, `run.bat` tells you instead of starting a second one.
**After the code changes, close the window and run `run.bat` again** to see the changes.

### Sample accounts

Five **fictional** people with **synthetic** records, each showing a different situation. They are created automatically the first time the app
starts, are **kept in the database** (still there after logout and restart) and have fully **independent** records.
On the login page, click a name to fill in the form.

| # | Situation | Sample user | Email | Password |
|---|---|---|---|---|
| 1 | Stable monthly income | Nadia Hussain | `nadia@example.com` | `Nadia@123` |
| 2 | Irregular freelance income | Demo Freelancer | `demo@finai.app` | `demo1234` |
| 3 | High income with savings and reserve | Bilal Ahmed | `bilal@example.com` | `Bilal@123` |
| 4 | Low income, high expenses | Hamza Ali | `hamza@example.com` | `Hamza@123` |
| 5 | Invoices, pending payments, accrual accounting | Zainab Qureshi | `zainab@example.com` | `Zainab@123` |

Sample data is dated relative to the day it was first created. To put a sample account back to its original data, log in as that user and use
**Settings → Reset sample data**. These passwords belong to fictional accounts only; never reuse a real password.

### New users

A new account starts **empty and independent**. After registering you see a *Getting started* checklist. Fields marked optional can be skipped.
**Load sample data** (optional) adds clearly labelled synthetic records to an empty account, and **Remove sample data** deletes only those.
See [`FINAI_NEW_USER_GUIDE.md`](FINAI_NEW_USER_GUIDE.md).

### Where accounts come from

Accounts are created when someone **registers** in the app and are stored in the local database (`instance/finai.db`),
with passwords saved as hashes. Each user sees only their own records. The public datasets in `Data/public/` contain
**no user accounts**: they are summary statistics used on the *Data & Insights* page. This is a local prototype, so it has
no real users unless people register on this computer.

## 5. Running the tests

Double-click **`test.bat`** (or run `.venv\Scripts\python -m pytest -v`). 72 automated tests check:

* every journal entry balances, and unbalanced entries are rejected;
* invoice income is counted **once** (accrual when issued, cash when paid - never twice);
* partial payments and platform fees, over-payment protection;
* reserve transfers are **not** expenses and cannot overdraw cash or the reserve (even back-dated);
* write-offs are accrual expenses only; edits and deletes keep the books consistent;
* trial balance and balance sheet balance; demo data passes the full integrity check;
* SMA / EMA formulas, backtest error measures, smoothing simulation (the report's $1,000 / $200 example), allocation plan;
* budget variance sign and near/over status;
* every page loads; a full register → income → expense → invoice → payment → transfer → budget workflow;
* CSRF protection and that one user cannot see another user's data;
* every sample account can log in, has balanced books, and resetting one leaves the others unchanged;
* the five sample situations behave as described (stable, irregular, high income, low income, pending invoices);
* sample accounts keep their data after a restart and are independent of each other;
* a new account starts empty, sample data can be loaded and removed without touching the user's own records;
* normal screens contain no formulas or developer notes.

## 6. Optional: refresh the dataset statistics

The two public datasets live in `Data/public/` (citations and licences in `Data/public/SOURCES.md`).
`prepare_data.bat` writes the summary `finai/data/market_stats.json` used on the *Data & Insights* page.
The summary is already included, so this is only needed if the files change.

---

## 7. Demonstration script (step by step)

1. **Log in** → on the login page click **Demo Freelancer**, then *Log in*. Point out the **DEMO DATA** banner (synthetic data).
   To show different situations, log out and log in as **Nadia** (stable income), **Bilal** (high income, big reserve), **Hamza**
   (low income, high expenses) or **Zainab** (late-paying clients, many unpaid invoices). Then **Create an account** live to show
   a clean empty start with a checklist, use **Load sample data**, and finish with **Remove sample data**.
2. **Dashboard** → explain *Safe to spend*: cleared cash − essential bills still to pay − tax provision − suggested saving.
   Show *Income received* vs *Earned* and *Unpaid invoices* (earned but not received, so not counted as cash).
   Show the 12-month chart: income jumps up and down while expenses stay steady - the core problem.
3. **Invoices** → open an invoice → show its **journal entries**: issuing it posts *Dr Accounts Receivable / Cr Income*;
   the payment posts *Dr Cash (+ Dr Fees) / Cr Accounts Receivable* - income is **not counted twice**.
   Record a partial payment with a fee on the unpaid *Orbit Labs* invoice. Show the overdue *Kite Media* invoice and the write-off option.
4. **Accounting** → compare the **cash basis** and **accrual basis** statements for a month; show *Books are balanced*.
5. **Journal & Ledger** → every entry has equal debits and credits; click an account to see its ledger.
   **Trial Balance** → totals equal; **Balance sheet** → Assets = Liabilities + Equity.
6. **Expenses** → *+ Expense* → add e.g. Dining 30.00 → it appears in the journal as *Dr Dining / Cr Cash*.
7. **Budgets** → show variance (*Actual − Budget*), the near/over badges, edit a budget and save, *Copy budgets from last month*.
8. **Income Forecast** → switch EMA ↔ SMA, change α / window, switch cash ↔ accrual basis.
   Show the **backtest table** (each month forecast using only earlier months) and that EMA/SMA are compared with the naive rule.
   Stress that the errors are measured on synthetic demo data.
9. **Income Smoothing** → walk through the **6-step allocation plan**; click *Apply suggestion* (a transfer, not an expense - check the
   dashboard expenses do not change). Show the **simulation**: variation of "pay" drops sharply when a fixed baseline is paid from the reserve.
   In **What-if**, type `1000, 200` with baseline `600` - the report's example.
10. **Nudges & Tips** → reminders are worded supportively, each with an icon and label.
11. **Reports** → monthly report in plain words, print to PDF, download CSV exports.
12. **Data & Insights** → real U.S. BLS spending shares for self-employed households; the real Online Labour Index series and the
    forecast-method test on it. Say plainly that the naive "same as last month" rule had the lowest error on that series.
13. Optional: **Settings** → change savings rule / reserve target / tax set-aside and watch the plan change.

---

## 8. How the accounting works

Chart of accounts (created for every user): Cash & Bank, Reserve Fund (Savings), Accounts Receivable,
Opening Balance Equity, income accounts (Freelance Project Income, Gig / Platform Earnings, Other Income)
and expense accounts (Rent, Utilities, Internet & Phone, Groceries, Transport, Health - marked *essential* -
plus Software, Platform & Bank Fees, Bad Debts, Dining, Shopping, Education, Other).

| Event | Debit | Credit |
|---|---|---|
| Opening balances | Cash, Reserve Fund | Opening Balance Equity |
| Income received immediately | Cash | Income account |
| Expense paid | Expense account | Cash |
| Invoice issued (earned) | Accounts Receivable | Freelance Project Income |
| Invoice payment received | Cash (net) + Platform & Bank Fees (fee) | Accounts Receivable |
| Invoice written off | Bad Debts | Accounts Receivable |
| Save to reserve | Reserve Fund | Cash |
| Withdraw from reserve | Cash | Reserve Fund |

* All amounts are stored as **integer cents** - no floating-point rounding errors.
* `post_journal()` refuses any entry whose debits ≠ credits; every business record creates exactly one journal entry,
  which is re-posted when the record is edited and removed when it is deleted.
* **Cash basis** income = direct income + invoice payments received. **Accrual basis** income = direct income + invoices issued.
* **Variance** = Actual − Budget (positive = over budget). Reserve transfers never count as spending.

## 9. Forecasting and smoothing

* **SMA** = average of the last *n* months. **EMA**: EMA₀ = X₀, EMAₜ = α·Xₜ + (1−α)·EMAₜ₋₁.
* **Walk-forward backtest**: each past month is forecast using only earlier months; MAE, RMSE, MAPE and bias are reported
  and compared with the naive "same as last month" rule. The rough range is forecast ± RMSE.
* Forecasts are saved each month and later shown next to the actual result - a genuine out-of-sample check.
* Already-invoiced amounts due soon are shown *beside* the forecast, not added to it (that would double count).
* **Smoothing**: choose a monthly baseline ("salary", automatic = 6-month average after-tax income). Months above it save the surplus;
  months below it draw from the reserve. Reserve target = essential monthly costs × target months (default 3).

## 10. Data sources

| Dataset | Type | Used for |
|---|---|---|
| [Online Labour Index](https://doi.org/10.6084/m9.figshare.3761562.v3042) (Kässi, Hadley & Lehdonvirta), CC BY 4.0, May 2016 to Aug 2024 | **Real** index of online freelance *demand* (not earnings) | Testing SMA / EMA / naive on a real time series |
| [U.S. BLS Consumer Expenditure Survey](https://www.bls.gov/cex/tables.htm) 2025, Table 1904 | **Real** survey of U.S. households | Spending-share benchmark for self-employed households |
| Demo account | **Synthetic**, invented by the app, no dataset used | Demonstrating every feature |

**Result on the real series** (99 months, 96 one-step forecasts, default settings, not tuned):

| Method | MAE (index points) | MAPE |
|---|---|---|
| Naive (last month) | 9.10 | 6.3% |
| EMA (α = 0.5) | 9.76 | 6.7% |
| SMA (n = 3) | 10.69 | 7.3% |

The naive rule did best here. This index changes gradually, so averaging lags behind it. It says nothing about how accurately an
individual's income can be forecast. No suitable open dataset of dated, month-by-month freelancer payments was found.
The app does not need any dataset to work.

## 11. Limitations

* Forecasts use simple statistics on limited history; real income depends on clients and platforms.
* Accuracy depends on correct user entries. No bank integration (manual entry only).
* Expenses are recorded when paid (no accrued bills / liabilities in this version).
* Tax set-aside is a simple percentage, not a tax calculation. Single currency per user.
* Planning tool only - not professional financial or tax advice.

## 12. Project structure

```
FinAI/
├── app.py                  # starts the web server
├── install.bat / run.bat / test.bat / prepare_data.bat
├── requirements.txt
├── finai/
│   ├── __init__.py         # creates the Flask app, CSRF protection, template filters
│   ├── schema.sql          # database tables
│   ├── db.py               # SQLite connection
│   ├── money.py            # cents <-> money, month helpers
│   ├── accounting.py       # double-entry engine, invoices, receipts, reserve, reports
│   ├── forecasting.py      # SMA, EMA, backtest
│   ├── smoothing.py        # reserve simulation and 6-step allocation plan
│   ├── budgeting.py        # budgets and variance
│   ├── planner.py          # combines the above for the pages
│   ├── nudges.py           # behavioural nudges
│   ├── demo_data.py        # synthetic demo account
│   ├── data/market_stats.json
│   ├── routes/             # one file per page group
│   ├── templates/          # HTML pages (Jinja2)
│   └── static/             # CSS (theme.css = colours), JS, Bootstrap, Chart.js
├── scripts/prepare_datasets.py
├── tests/                  # pytest tests
└── Data/public/            # public datasets + SOURCES.md
```

The database is created automatically at `instance/finai.db`. Delete that file to start from scratch.

## 13. Troubleshooting

* **"Python was not found"** - install Python from python.org and tick *Add python.exe to PATH*, then run `install.bat` again.
* **Port 5000 in use** - set another port: `set FINAI_PORT=5050` then `.venv\Scripts\python app.py`.
* **Page says "Invalid or missing form token"** - reload the page and submit again.
* **Start completely fresh** - stop the app and delete the `instance` folder.
