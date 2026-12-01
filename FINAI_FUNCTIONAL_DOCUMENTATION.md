# FINAI – Functional Documentation

**FINAI: Freelancer Income Smoother & Budget Predictor**

This document explains **what FINAI does and how to use each part of it**. It does not describe the source code.
It is written for a beginner and is detailed enough to prepare a university presentation.

> Everything in the sample accounts is **synthetic** (made up). The people in them are fictional.

---

## Contents

1. [What problem FINAI solves](#1-what-problem-finai-solves)
2. [The big picture: how the modules connect](#2-the-big-picture-how-the-modules-connect)
3. [Words used in FINAI](#3-words-used-in-finai)
4. [User accounts and privacy](#4-user-accounts-and-privacy)
5. [Getting started and sample data](#5-getting-started-and-sample-data)
6. [Dashboard](#6-dashboard)
7. [Income](#7-income)
8. [Expenses](#8-expenses)
9. [Invoices](#9-invoices)
10. [Accounting (books)](#10-accounting-books)
11. [Budgets](#11-budgets)
12. [Income Forecast](#12-income-forecast)
13. [Income Smoothing and the Reserve Fund](#13-income-smoothing-and-the-reserve-fund)
14. [Nudges and Tips](#14-nudges-and-tips)
15. [Reports](#15-reports)
16. [Data & Insights](#16-data--insights)
17. [Settings](#17-settings)
18. [The five sample accounts](#18-the-five-sample-accounts)
19. [A complete example from start to finish](#19-a-complete-example-from-start-to-finish)
20. [How to explain FINAI in a presentation](#20-how-to-explain-finai-in-a-presentation)
21. [Limitations](#21-limitations)

---

## 1. What problem FINAI solves

A salaried person gets the same pay on the same date every month. A freelancer or gig worker does not.
One month may bring $1,200 and the next only $400, while rent, bills and food cost about the same every month.

Many people spend freely in a good month and then struggle in a slow one. Clients may also pay days or weeks after the work is done,
so "money earned" and "money in the bank" are different things.

**FINAI helps by:**

- keeping an accurate record of what you earned, what you actually received and what you spent;
- showing how much is **safe to spend** after bills and savings;
- guiding you to save in good months and use that **reserve fund** in slow months;
- estimating the income you can expect next month;
- watching your budgets and sending friendly reminders.

FINAI is a planning and record-keeping tool. It does not move real money, connect to banks or give tax or legal advice.

---

## 2. The big picture: how the modules connect

```
                         ┌───────────────┐
   Income  ────────────► │               │
   Invoice ─► Payment ─► │  Accounting   │ ───► Dashboard ───► Forecast
   Expenses ───────────► │   records     │         │   ▲           │
   Reserve transfers ──► │ (your books)  │         │   │           ▼
                         └───────────────┘         │   │      Income Smoothing
                                 ▲                 ▼   │      (suggested saving,
                  Budgets ───────┘            Nudges    └──── safe to spend)
                                                  │
                                              Reports
```

**The main chain: Income → Invoice → Payment → Accounting records → Dashboard → Forecasting**

1. You **create an invoice** when you finish work. FINAI records that you **earned** the money, but your cash does not change yet.
2. When the client pays, you **record the payment**. Your **cash goes up** and the unpaid amount goes down. The income is **not counted twice**.
3. Direct income (for example a platform payout) and expenses are recorded the moment money moves.
4. Every one of these actions automatically writes a balanced entry in the **Accounting records**.
5. The **Dashboard** and **Reports** are calculated from those records, so their numbers always agree with each other.
6. Your monthly income history feeds the **Forecast**, which estimates the coming month.
7. The forecast, your bills and your reserve feed **Income Smoothing**, which suggests how much to save and how much is safe to spend.
8. **Budgets** compare what you planned with what you spent, and **Nudges** warn you early.

| If you do this … | … these places update |
|---|---|
| Add income | Cash, Dashboard, Accounting, Reports, Forecast, Safe to spend |
| Create an invoice | Unpaid invoices, income *earned* (accrual), Dashboard, Forecast (earned view) |
| Record a payment on an invoice | Cash, unpaid amount, invoice status, money *received*, Dashboard, Forecast |
| Add an expense | Cash, budget progress, Dashboard, Accounting, Reports, Nudges |
| Move money to the reserve | Reserve balance, cash, Dashboard, Smoothing (not counted as spending) |
| Set a budget | Budget status, Dashboard, Nudges |

---

## 3. Words used in FINAI

| Word | Meaning |
|---|---|
| **Income received** (cash) | Money that actually reached you. |
| **Income earned** (accrual) | Work you have done and billed, even if the client has not paid yet. |
| **Unpaid invoices** (receivables) | Money clients owe you. It is *not* available to spend yet. |
| **Cash & bank** | The money you can use right now. |
| **Reserve fund** | Savings kept for slow months. Kept apart from everyday cash. |
| **Essential costs** | Things you must pay every month, such as rent, bills and food. |
| **Safe to spend** | Money left for flexible spending after bills, tax and saving. |
| **Budget** | The limit you set for a category in a month. |
| **Forecast** | An estimate of coming income based on your own history. |
| **Overdue** | An invoice past its due date and still unpaid. |
| **Write-off** | Treating an unpaid invoice as lost because the client will not pay. |

---

## 4. User accounts and privacy

**Purpose.** Lets several people use the same copy of FINAI, each with their own private records.

**What you can do**

- **Create an account** (Register).
- **Log in** and **log out**.
- Use a ready-made **sample account** to explore (see [section 18](#18-the-five-sample-accounts)).

**What you enter**

| Field | Required? | Notes |
|---|---|---|
| Name | Yes | Shown in the app. |
| Email | Yes | Used to log in. Must be unique. |
| Password | Yes | At least 6 characters. |
| Currency | Optional | Default USD. |
| Cash you have now | Optional | Your starting cash. |
| Savings set aside | Optional | Your starting reserve. |

**How data is stored.** Everything is saved in a local database file on the computer running FINAI.
Passwords are stored in scrambled (hashed) form, never as plain text. Every record belongs to exactly one user,
and each screen only ever reads the logged-in user's records.

**Connections.** A new account is completely **independent**: it starts with no income, expenses, invoices or budgets,
and never shares anything with a sample account or another user.

**Example.** Sara registers with only her name, email and password. She sees an empty welcome screen and a checklist.
Bilal (a sample user) cannot see anything Sara adds, and she cannot see his.

---

## 5. Getting started and sample data

**Purpose.** Guides a new user through the first steps and lets them look around before entering real data.

**Getting started checklist** (sidebar → *Getting started*) shows seven steps, ticked automatically:

| Step | Needed? |
|---|---|
| Record your first income | Needed |
| Record an expense | Needed |
| Set a monthly budget | Needed |
| Create an invoice | Optional |
| Move money into your reserve | Optional |
| Add your starting balances | Optional |
| See your income forecast | Optional (appears after about three months of income) |

**Empty state.** Until you record something, the Dashboard shows a friendly welcome page instead of zeros and empty charts,
so you are never shown misleading figures.

**Sample data (optional).**

- **Load sample data** adds about six months of synthetic income, invoices, expenses and budgets to a brand-new, empty account.
- It is clearly labelled **Sample data**, with a banner on every page.
- **Remove sample data** deletes only the sample records. Anything you typed yourself stays.
- It is only offered when the account has no records, so it can never be mixed into data you already entered.
- If you edit a sample record, it becomes yours and is kept when you remove the rest.

**Connections.** Sample data feeds every module exactly like real data, so you can see the full picture straight away.

---

## 6. Dashboard

**Purpose.** One page that answers "How am I doing this month?"

**What you see**

- **Safe to spend this month**: the big number at the top, with the breakdown beside it
  (cash you have, essential bills still due, tax set aside, suggested saving).
- **Reserve progress ring**: how far your reserve is toward its target.
- **Four colour cards**: Cash & bank, Reserve fund (and how many months of essentials it covers),
  Income received this month (with earned and unpaid amounts), and Spent this month.
- **Charts**: income vs expenses for the last 12 months, and your reserve balance month by month.
- **Smart nudges**: up to three of the most important reminders.
- **Income forecast**: expected income for the coming month with a likely range.
- **Budgets**: your categories closest to their limit.
- **Spending**: this month's spending by category.
- **Unpaid invoices** and **Recent activity**.

**What you enter.** Nothing. The dashboard only displays results from other modules.

**How it is calculated.** *Safe to spend = cash − essential bills still to pay this month − tax set-aside − suggested saving.*
Unpaid invoices are **not** included because you do not have that money yet.

**Connections.** It reads from Income, Expenses, Invoices, Budgets, Reserve, Forecast and Nudges.

**Example.** Cash is $1,500, essential bills still due are $400, tax set-aside is $50 and the suggested saving is $150.
Safe to spend is $1,500 − $400 − $50 − $150 = **$900**.

---

## 7. Income

**Purpose.** Records money that reaches you straight away, such as a platform payout, a cash job or a gift.

**What you can do:** add, edit, delete, search and filter by month or category. The page also lists payments you received for invoices.

**What you enter**

| Field | Required? |
|---|---|
| Date | Yes |
| Amount | Yes |
| Category (Freelance Project Income, Gig / Platform Earnings, Other Income, or your own) | Yes |
| Client / source | Optional |
| Description | Optional |

**How it is stored.** One income record; your cash increases by the amount; the same action is written to the accounting records.

**Connections.** Cash, Dashboard, Forecast (income history), Reports, Accounting.

**Example.** A delivery platform pays you $85 on Friday. Add income: $85, category *Gig / Platform Earnings*, source "Delivery app".
Your cash rises by $85 and this month's income received rises by $85.

---

## 8. Expenses

**Purpose.** Records money you spent.

**What you can do:** add, edit, delete, search and filter. Categories marked *essential* (rent, utilities, internet and phone, groceries,
transport, health) are treated as must-pay costs.

**What you enter:** date, amount and category (required); payee and description (optional).

**How it is stored.** One expense record; your cash decreases; written to the accounting records.

**Connections.** Cash, Budgets (spending against limits), Dashboard, Nudges, Smoothing (essential costs set the reserve target), Reports.

**Example.** You pay $350 rent. Add expense: $350, *Rent*. Cash falls by $350 and the Rent budget bar fills.

---

## 9. Invoices

**Purpose.** Tracks work you billed to a client and when you are paid. This is how FINAI separates **earned** from **received**.

**What you can do**

- Create, edit and delete invoices.
- Record a payment (full or partial), with an optional platform or bank **fee**.
- See each invoice's status: **Unpaid, Partly paid, Overdue, Paid, Written off**.
- **Write off** an invoice if the client will never pay, and reverse it later if they do.
- Filter the list by status.

**What you enter**

| Field | Required? |
|---|---|
| Client | Yes |
| Amount | Yes |
| Issue date (when the work was done) | Yes |
| Due date | Yes |
| Invoice number | Optional (filled in automatically) |
| Work description | Optional |
| "Already paid in full" with fee and method | Optional |

**How it is stored.** The invoice is recorded as income **earned** and as money **owed to you**. Each payment is stored separately.

**What happens when you are paid.** Your cash goes up by the payment (minus any fee), the amount owed goes down, and the fee is recorded as an expense.
Income is **not** counted again, because it was already counted when you issued the invoice.

**Connections.** Dashboard (unpaid invoices, earned vs received), Accounting (cash vs accrual), Forecast, Nudges (overdue invoices), Reports.

**Example.** On 20 January you finish a $500 logo job and create an invoice due 3 February.

- January: earned income **$500**; received income **$0**; unpaid invoices **$500**.
- On 10 February the platform pays you but keeps a $50 fee. Record payment: $500, fee $50.
- February: received income **$500**; cash **+$450**; a $50 fee expense; unpaid invoices **$0**.

Over the two months the $500 was counted as income **once**.

---

## 10. Accounting (books)

**Purpose.** Gives you proper, trustworthy records, the kind an accountant or tax adviser expects. You never have to write these entries yourself.
FINAI creates them automatically whenever you add, change or delete something.

**What you can see**

| Screen | What it shows |
|---|---|
| **Accounting** | Cash view vs accrual view of income and expenses for any month, plus a check that your records are in order. |
| **Journal & Ledger** | Every entry in your books, and the history of each account (cash, reserve, unpaid invoices, income and expense accounts). |
| **Trial Balance** | The balance of every account; both totals must match. |
| **Balance sheet** | What you own (cash, reserve, money owed to you) and what it adds up to. |

**Cash view vs accrual view**

- **Cash view:** income when the money arrives.
- **Accrual view:** income when the work is done.
- Use the cash view to know what is in your pocket and the accrual view to know how much work you earned for.

**Double-entry bookkeeping in one sentence.** Every money event is recorded on two sides that must be equal (a debit and a credit),
so mistakes show up immediately.

| What happens | Debit (where it went) | Credit (where it came from) |
|---|---|---|
| You receive $85 platform pay | Cash | Gig income |
| You pay $350 rent | Rent | Cash |
| You issue a $500 invoice | Unpaid invoices | Project income |
| The client pays the invoice | Cash | Unpaid invoices |
| You save $200 | Reserve fund | Cash |

**Important rules built in**

- Entries always balance.
- Income is not counted twice when an invoice is paid.
- Moving money to the reserve is **savings, not spending**.
- Records cannot be left half-finished: if one part fails, nothing is saved.

**What you enter.** Nothing, except optional filters. It is automatic.

**How it is stored.** Each business record has one matching journal entry made of two or more lines.
Editing a record replaces its entry; deleting a record removes it.

**Connections.** It is the common source for the Dashboard, Reports and the Forecast.

---

## 11. Budgets

**Purpose.** Lets you set a spending limit for each category in each month and see how you are doing.

**What you can do:** set or clear a limit per category, move between months, and **copy last month's budgets**.

**What you enter:** a monthly amount for each category you want to limit. Leave a box empty for no budget.

**What you see**

- Budget, actual spending and how far over or under you are.
- A status for each category: **On track**, **Near limit** (80% used or more) or **Over budget**.
- A chart comparing budget with actual spending.

**Connections.** Expenses fill the "actual" column. Nudges warn you when a category nears or passes its limit.
Money moved to the reserve never counts against a budget.

**Example.** Dining budget $60. You spend $64.50. The bar turns red, the category shows **Over budget** by $4.50,
and a friendly reminder appears.

---

## 12. Income Forecast

**Purpose.** Estimates the income you can expect next month, using your own history.

**What you see**

- **Expected income** for the coming month and a **likely range**.
- Your **12-month average** (lowest and highest month).
- **How much your income varies** from month to month.
- A chart of your income, what the forecast would have said, and the coming month.
- **How reliable is it?** In plain words, how far off past forecasts were.
- **Already invoiced**: unpaid invoices due soon (shown for information, not added again).
- **Past forecasts vs what happened**, and your **saved forecasts**.

**What you can adjust** ("Adjust forecast" button)

| Setting | Meaning |
|---|---|
| Forecast | *Money received* (best for spending plans) or *income earned* (including unpaid invoices). |
| Method | *Recent months count more* or *all recent months count equally*. |
| Months to average | How many months to include in the equal-weight method. |
| Reaction speed | How quickly the forecast reacts to a change (higher = faster). |

**How it works (simple).**

- *Equal weight* averages your last few months.
- *Recent months count more* gives the newest months a bigger say.
- It needs at least three months of income to be taken seriously; with less it says the estimate is based on limited records.

**Worked example.** Your last three months of income were $1,000, $400 and $900.

- Equal weight over 3 months: ($1,000 + $400 + $900) ÷ 3 ≈ **$767**.
- Recent-weighted (reaction speed 0.5): $1,000 → 0.5×$400 + 0.5×$1,000 = $700 → 0.5×$900 + 0.5×$700 = **$800**.

**Honesty note.** A forecast is a guide, not a promise. FINAI saves each month's forecast and later shows the real result beside it,
so you can see how it performed. FINAI does not claim any accuracy beyond what your own history shows.

**Connections.** Reads your income history; feeds the Dashboard card and Nudges (for example, "forecast may be below essential costs").

---

## 13. Income Smoothing and the Reserve Fund

**Purpose.** Turns uneven income into steady spending money. You save in strong months and use that reserve in slow months,
so you can pay yourself something close to a regular salary.

**What you see**

- **Reserve fund** and how many months of essential costs it could cover.
- **Reserve target**: your target number of months × your monthly essential costs.
- **Steady monthly pay**: the amount you aim to live on each month (automatic from recent income, or set by you in Settings).
- **This month's plan**: cash you have, essential bills still to pay, tax set aside, suggested saving and **Safe to spend**.
- **Move money**: one-click **Apply suggestion** to save, or **Cover shortfall** from the reserve; or enter your own transfer.
- **What if you had paid yourself a steady amount?** A look back at your history with a steadier monthly pay.
- **What-if scenario**: type your own monthly incomes and see how the reserve would behave.

**What you enter (only when moving money)**

| Field | Required? |
|---|---|
| Direction (Cash → Reserve, or Reserve → Cash) | Yes |
| Amount | Yes |
| Date | Yes (today by default) |
| Note | Optional |

**The suggested saving.** FINAI suggests the larger of (a) your savings rule (a percentage of income received this month) and
(b) any income above your steady pay, never more than the reserve needs to reach its target and never more than the cash you have.

**Safe protections.** FINAI will not let you move more than you have, and it checks dates so a back-dated withdrawal can never make a later balance negative.
Unpaid invoices are never treated as cash.

**Connections.** Reads cash, essential costs, income and the forecast. Writes reserve transfers into the Accounting records.
The result flows to the Dashboard's "Safe to spend" and the reserve progress ring.

**Worked example (the report's example).** You receive $1,200 in a good month and $400 in a slow one. Your steady monthly pay is $800.

- Good month: income $1,200 → save **$400** into the reserve; you spend $800.
- Slow month: income $400 → take **$400** out of the reserve; you still spend $800.

Spending money stayed steady even though income did not.

---

## 14. Nudges and Tips

**Purpose.** Short, friendly reminders so you notice problems early. They are written to inform, not to scold.

**Examples**

- "Dining & Entertainment is over budget."
- "Rent is close to its budget."
- "Your reserve covers less than one month."
- "Above-average income this month: consider saving some."
- "Forecast income may be below essential costs."
- "Cash may not cover this month's essentials."
- "An invoice is still unpaid."

Each reminder has an icon, a label (Good news, Tip, Heads-up, Needs attention) and a link to the right screen, so it is understandable without relying on colour.
The Dashboard shows the three most important; the **Nudges & Tips** page shows all.

**Connections.** Built from Budgets, Reserve, Forecast, Invoices and Cash.

---

## 15. Reports

**Purpose.** Summaries you can read, print or give to an accountant.

**What you can do**

- **Monthly report**: a plain-words summary, cash and accrual results, and budget results for any month.
- **12-month summary**: income, expenses, saving and withdrawals for the last year, with category breakdowns.
- **Print / PDF**: use the Print button and choose "Save as PDF".
- **Download CSV** files for Excel: monthly summary, income & expenses, invoices, and the full journal.

**What you enter.** Only the month to view.

**Connections.** Reads the same records as the Dashboard, so the numbers always agree.

---

## 16. Data & Insights

**Purpose.** Shows how FINAI's ideas compare with real-world data.

- **Spending of self-employed households** (U.S. Bureau of Labor Statistics, 2025): shares of spending by category compared with all households.
- **Online freelance demand** (Online Labour Index, 2016–2024): shows how much freelance demand changes over time,
  and how FINAI's forecast methods performed on that real series.

These are **real public datasets with limits**: they describe the U.S. and global platforms, not your own finances, and the Online Labour Index measures demand,
not earnings. The page lists sources and licences. Sample accounts do **not** use these datasets.

---

## 17. Settings

**Purpose.** Your profile and planning preferences.

| Setting | What it does | Default |
|---|---|---|
| Name | Shown in the app. | – |
| Currency | The symbol used for your money. Changing it does **not** convert existing amounts. | USD |
| Savings rule (% of income) | Used for the suggested saving. | 20 |
| Reserve target (months) | How many months of essential costs your reserve should cover. | 3 |
| Tax set-aside (%) | A planning estimate of income to hold back for tax (not a tax calculation). | 0 |
| Steady monthly pay | Your target monthly pay. Leave empty for automatic. | automatic |
| Default forecast method, months, reaction speed | Starting values for the Forecast screen. | recent months count more, 3, 0.5 |
| Opening balances | Cash and reserve you had when you started, with a date. | 0 |
| Categories | Add your own income or expense categories, rename them, and mark expense categories as **essential**. | built-in list |

Sample accounts also have **Reset sample data**, which puts that account back to its original synthetic data.

---

## 18. The five sample accounts

These accounts are created automatically the first time FINAI starts and are **kept in the database**, so they are still there after you log out,
close FINAI and open it again. Each one has its own separate records and a different financial situation.
**All people and records are fictional and synthetic.** They are not real users and do not come from any dataset.

| # | Situation | Sample user | Email | Password |
|---|---|---|---|---|
| 1 | **Stable monthly income**: one long-term client pays the same amount every month | Nadia Hussain | `nadia@example.com` | `Nadia@123` |
| 2 | **Irregular freelance income**: busy months and quiet months | Demo Freelancer | `demo@finai.app` | `demo1234` |
| 3 | **High income with savings and reserve**: strong earnings, healthy reserve | Bilal Ahmed | `bilal@example.com` | `Bilal@123` |
| 4 | **Low income, high expenses**: spending is close to or above earnings | Hamza Ali | `hamza@example.com` | `Hamza@123` |
| 5 | **Invoices and pending payments**: clients pay late, so earned income is ahead of cash | Zainab Qureshi | `zainab@example.com` | `Zainab@123` |

**What to look for**

1. **Nadia:** the same income every month, steady saving, a growing reserve. Forecast is flat and reliable.
2. **Demo Freelancer:** income swings widely; the reserve is used in some months.
3. **Bilal:** income well above spending, reserve above its target, several clients.
4. **Hamza:** many small payouts, spending close to or above income, a thin cushion, "needs attention" reminders and a shortfall warning.
5. **Zainab:** large unpaid and overdue invoices, a partly paid invoice and a written-off one. The **Accounting** screen shows more **earned** than **received**.

**Facts about the sample accounts**

- Records are stored in the database like any user's; nothing is hard-coded on screen.
- Each account's records are independent of the others.
- They are dated relative to the day they were first created.
- You may change them. To restore one, log in as that user and use **Settings → Reset sample data**.
- Sample accounts do not offer "Load/Remove sample data" because they are already sample accounts.

---

## 19. A complete example from start to finish

Meet **Sara**, a freelance writer. She creates an account in USD and starts with $300 cash and $100 in savings.

| Date | What Sara does | Where | Effect |
|---|---|---|---|
| 1 Mar | Pays $250 rent | Expenses | Cash $300 → $50 |
| 5 Mar | Finishes an article and bills the client $600 | Invoices | Earned **$600**; received **$0**; unpaid **$600** |
| 12 Mar | Receives a $60 gig payout | Income | Cash $110 |
| 20 Mar | Sets budgets (Groceries $120, Dining $50) | Budgets | Dashboard now tracks her limits |
| 2 Apr | Client pays the $600 invoice, platform fee $60 | Invoices → Record payment | Cash **+$540**; unpaid $0; fee $60 expense |
| 3 Apr | Saves $200 from the good month | Income Smoothing | Reserve $300; cash lower by $200; *no expense* |
| End Apr | Looks at the dashboard | Dashboard | Safe to spend, reserve progress, nudges |
| May | A few months of income recorded | Forecast | Expected income for next month appears |
| June | Opens the monthly report | Reports | Cash result, accrual result and budget results |

**How the modules connected:** the invoice created *earned* income (March) and a payment later created *received* income (April).
Both sat in the Accounting records. The Dashboard and Reports read from those records. The income history then fed the Forecast,
and the Forecast, bills and reserve fed the "safe to spend" figure.

---

## 20. How to explain FINAI in a presentation

**One-sentence pitch.** "FINAI helps freelancers whose income goes up and down by showing what they earned, what they actually received,
how much is safe to spend, and how to save in good months for slow ones."

**A five-minute flow**

1. **The problem:** $1,200 one month, $400 the next, but rent never changes.
2. **Log in** as *Demo Freelancer* and show the Dashboard: Safe to spend, reserve ring, 12-month chart.
3. **Invoices:** open an unpaid invoice. Explain earned vs received. Record a payment and show cash change and that income is not counted twice.
4. **Accounting:** show the cash view vs the accrual view for one month, and that the records are in order.
5. **Budgets:** show an over-budget category and its reminder.
6. **Forecast:** show expected income and "How reliable is it?". Say honestly that a forecast is a guide.
7. **Income Smoothing:** show the plan and *Apply suggestion*, then the "paid yourself a steady amount" chart.
8. **Different people:** log in as Nadia (stable), Hamza (tight) and Zainab (late payers) to show the app adapts to each situation.
9. **New user:** register a new account to show a clean empty start, then *Load sample data* and *Remove sample data*.

**Likely questions**

| Question | Short answer |
|---|---|
| Are the five users real? | No. They are fictional sample accounts with synthetic records. |
| Where do accounts come from? | People register in the app. Accounts are stored in a local database with hashed passwords. |
| Do the datasets contain users? | No. They are public statistics used for comparison on the Data & Insights page. |
| Is the forecast accurate? | It is a guide. FINAI shows how past forecasts compared with reality and does not claim more than your history supports. |
| Why separate "earned" and "received"? | Because clients pay late. Spending money you have not received is the common freelancer mistake. |
| Is saving to the reserve an expense? | No. It is moving your own money to a different pocket. |
| Does it connect to a bank? | No. Records are entered by hand. That is listed as future work. |

---

## 21. Limitations

- Forecasts use simple methods on limited history and cannot predict new clients or lost work.
- Results depend on correct entries made by the user. There is no bank connection.
- Each user has one currency; changing it does not convert past amounts.
- Bills are recorded when paid; future unpaid bills and loans are not tracked.
- Tax set-aside is a planning percentage, not a tax calculation.
- This is a prototype that runs on one computer. It has not been tested with real freelancers.
- FINAI is a planning tool and not professional financial, accounting or tax advice.
