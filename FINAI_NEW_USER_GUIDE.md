# FINAI – New User Guide

A step-by-step guide for your first week with FINAI. No accounting knowledge is needed.

**How long it takes:** about 5 minutes to set up, then a few minutes whenever you get paid or spend money.

> New to the words? "Income received" means money that reached you. "Income earned" means work you have billed, even if you are not paid yet.
> See the word list at the end of this guide.

---

## Step 0: Start the app

1. Double-click **`run.bat`** in the FINAI folder.
2. Wait a few seconds. Your browser opens FINAI. Keep the black window open while you use it.
3. If the browser does not open, type **http://127.0.0.1:5000** in the address bar.

Want to look around before entering your own information? You have two choices:

- **Log in as a sample user** from the login page (their data is synthetic, made up). Or
- **Create your own account** (Step 1) and click **Load sample data** (Step 9).

---

## Step 1: Create your account

Click **Create an account** on the login page.

| Field | Required? | What to enter | Example |
|---|---|---|---|
| Your name | **Yes** | What you want to be called | `Sara Ahmed` |
| Email | **Yes** | An email you will remember. This is how you log in. | `sara@example.com` |
| Password | **Yes** | At least 6 characters | `my-secret-6` |
| Currency | Optional | The currency you earn and spend in. Default is USD. | `PKR` |
| Cash you have now | Optional | Money in your bank or wallet today | `500` |
| Savings set aside | Optional | Savings you already keep for hard times | `150` |

Everything marked *Optional* can be left empty and changed later in **Settings**. If you are not sure, leave it empty.

**Choosing a currency.** Pick the one you actually use. FINAI shows amounts with that currency's symbol. If you change currency later,
the symbol changes but **old amounts are not converted**, so choose carefully from the start.

When you finish, you land on a **Getting started** page. Your account is **private and empty**. You will not see anyone else's data and nobody sees yours.

---

## Step 2: Look at your checklist

**Getting started** (sidebar) lists seven steps. Each is ticked automatically when you do it.

| Step | Needed? |
|---|---|
| Record your first income | Needed |
| Record an expense | Needed |
| Set a monthly budget | Needed |
| Create an invoice | Optional |
| Move money into your reserve | Optional |
| Add your starting balances | Optional |
| See your income forecast | Optional (appears after about 3 months of income) |

Until you add something, your **Dashboard** shows a welcome page instead of empty charts and zeros. It fills in as you add records.

---

## Step 3: Check your profile (Settings, optional)

Open **Settings** (bottom of the sidebar). The defaults are sensible, so you can skip this and come back later.

| Setting | What to enter | Example |
|---|---|---|
| Name | Your display name | `Sara Ahmed` |
| Savings rule (% of income) | The share of income you would like to save. Default 20. | `15` |
| Reserve target (months) | How many months of essential costs you want in savings. Default 3. | `3` |
| Tax set-aside (%) | A share of income to hold back for tax. Default 0. Ask a tax adviser if unsure. | `5` |
| Steady monthly pay | The amount you want to live on each month. Leave empty and FINAI works it out from your recent income. | *(empty)* |
| Opening balances | Cash and savings you had when you started, with a date | `500` and `150` |

**Categories.** At the bottom of Settings you can add your own categories and tick **Essential** on expense categories you must pay every month
(rent, bills, food). Essentials decide how big your reserve should be.

---

## Step 4: Add your income

Use this for money that reaches you **straight away**: a platform payout, a cash job, a gift.
(For work you bill and get paid for later, use **Invoices**, Step 6.)

1. Click **+ Income** at the top (or **Income → Add income**).
2. Fill in:

| Field | Required? | Example |
|---|---|---|
| Date | Yes | today |
| Amount | Yes | `85` |
| Category | Yes | `Gig / Platform Earnings` |
| Client / source | Optional | `Delivery app` |
| Description | Optional | `Friday payout` |

3. Click **Save** (or **Save & add another** to enter several).

**Result:** your cash goes up by $85 and this month's *income received* goes up.

---

## Step 5: Add your expenses

1. Click **+ Expense**.
2. Fill in:

| Field | Required? | Example |
|---|---|---|
| Date | Yes | today |
| Amount | Yes | `350` |
| Category | Yes | `Rent` |
| Paid to | Optional | `Landlord` |
| Description | Optional | `March rent` |

3. Click **Save**.

**Result:** your cash goes down and the matching budget bar fills.

**Tip:** categories marked *(essential)* are the ones you must pay every month. Record them so FINAI knows your monthly essentials.
Do it for a month or two and the app learns your usual costs.

---

## Step 6: Create invoices (optional, for client work)

Use an invoice when you finish a job but the client will pay later.

1. Click **+ Invoice**.
2. Fill in:

| Field | Required? | Example |
|---|---|---|
| Invoice number | Optional | filled in for you |
| Client | Yes | `Pixel & Co` |
| Work description | Optional | `Logo and brand kit` |
| Amount | Yes | `600` |
| Issue date (when the work was done) | Yes | `5 March` |
| Due date | Yes | `19 March` |

3. Click **Save invoice**.

**Result:** the $600 counts as income you have **earned**. It appears under **Unpaid invoices**. Your cash does **not** change yet.

### When the client pays

1. Open the invoice from **Invoices** and use **Record a payment**.
2. Enter the **date**, the **amount** and, if a platform kept a fee, the **fee**.

| Example | Entry |
|---|---|
| Client pays everything, platform keeps $60 | Amount `600`, Fee `60` |
| Client pays half now | Amount `300` (status becomes *Partly paid*) |

**Result:** cash goes up by the amount minus any fee, the unpaid amount goes down, and the income is **not** counted twice.

### If a client never pays

Open the invoice and click **Write off**. You can reverse it later if they pay after all.

**Invoice status guide:** *Unpaid* → *Partly paid* → *Paid*; *Overdue* means past the due date; *Written off* means you gave up collecting.

---

## Step 7: Set a monthly budget

1. Open **Budgets** and choose the month.
2. Type a limit next to each category you want to control (leave the others empty).

| Category | Example limit |
|---|---|
| Rent | `350` |
| Groceries | `200` |
| Dining & Entertainment | `60` |
| Transport | `50` |

3. Click **Save budgets**. Next month, press **Copy budgets** to reuse them.

**What you will see:** each category shows **On track**, **Near limit** (80% used) or **Over budget**, plus a chart.
You also get a friendly reminder when a limit is close.

---

## Step 8: Save for slow months (reserve fund)

Your **reserve fund** is money kept apart for months when income is low.

1. Open **Income Smoothing**.
2. Read **This month's plan**. It shows your cash, essential bills still to pay, tax set aside and a **suggested saving**.
3. Click **Apply suggestion** to move the suggested amount into your reserve. Or use **Move money** to choose your own amount.

| To do this | Choose |
|---|---|
| Save $200 | Direction **Cash → Reserve**, amount `200` |
| Use $150 in a slow month | Direction **Reserve → Cash**, amount `150` |

**Good to know**

- Moving money to the reserve is **saving, not spending**. It will not count against your budgets.
- FINAI will not let you move more than you have.
- The **Safe to spend** number on your Dashboard shows what is left for flexible spending after bills, tax and saving.

**Try it:** in *What-if scenario* type incomes like `1200, 400, 1100, 300` with a steady pay of `700` to see how a reserve smooths the ups and downs.

---

## Step 9: Look around with sample data (optional)

On the **Getting started** page, **Load sample data** fills your account with about six months of **synthetic** (made-up) income, invoices,
expenses, savings and budgets. Every screen then has something to show.

- A **Sample data** banner appears on every page, so it is never confused with your own records.
- Click **Remove sample data** (on the banner or on Getting started) when you are done. It removes only the sample records.
  Anything you typed yourself stays.
- It is only offered while your account is empty, so it can never be mixed into data you already entered.
- If you edit a sample record, it becomes yours and stays when the rest is removed.

You can also explore the five ready-made sample accounts from the login page (see the table below).

---

## Step 10: Use the forecast

Open **Income Forecast** after you have a few months of income recorded.

- **Expected income** for next month and a **likely range**.
- **How reliable is it?** tells you in plain words how far off past forecasts were.
- Click **Adjust forecast** if you want to try a different method or see earned income instead of received income.

A forecast is a guide, not a promise. It becomes more useful with more months of history. If you only have one or two months, FINAI says so.

---

## Step 11: Check your reports

- **Reports → Monthly report:** a plain-words summary of the month and your budget results.
- **12-month summary:** your whole year at a glance.
- **Print / PDF:** use the Print button, then choose "Save as PDF".
- **CSV downloads:** open them in Excel or send them to an accountant.

---

## A simple weekly routine

| When | Do this | Time |
|---|---|---|
| When you get paid | **+ Income**, or **Record payment** on the invoice | 1 min |
| When you finish a client job | **+ Invoice** | 2 min |
| When you spend | **+ Expense** | 1 min |
| Once a week | Look at the **Dashboard** and any **Nudges** | 3 min |
| Start of each month | Set or copy **Budgets**; **Apply suggestion** for the reserve | 5 min |
| End of each month | Check the **Monthly report** | 5 min |

---

## Ready-made sample accounts

Log in from the login page (click a name to fill in the form). **All are fictional and their data is synthetic.**

| Situation | User | Email | Password |
|---|---|---|---|
| Stable monthly income | Nadia | `nadia@example.com` | `Nadia@123` |
| Irregular freelance income | Demo Freelancer | `demo@finai.app` | `demo1234` |
| High income with savings | Bilal | `bilal@example.com` | `Bilal@123` |
| Low income, high expenses | Hamza | `hamza@example.com` | `Hamza@123` |
| Invoices and pending payments | Zainab | `zainab@example.com` | `Zainab@123` |

Their data is kept after you log out and restart FINAI. To put one back to its original data: log in as that user, then **Settings → Reset sample data**.

---

## Common questions

**I made a mistake.** Open the record and click the pencil icon to edit, or the bin icon to delete. FINAI keeps everything consistent automatically.

**Why is "Safe to spend" lower than my cash?** It subtracts essential bills you still have to pay this month, tax you set aside and the suggested saving.

**Why are my unpaid invoices not in my cash?** Because you have not received that money yet. They are shown separately so you do not spend them too early.

**Why does the forecast say "limited records"?** You have fewer than three months of income recorded. Keep adding records.

**Can I use two currencies?** Each account uses one currency.

**Is my data shared?** No. It stays in a file on the computer running FINAI. Other users on the same copy of FINAI cannot see it.

**I forgot my password.** There is no reset yet, so keep it somewhere safe. For a fresh start, create a new account.

**Is this tax advice?** No. FINAI is a planning tool. Ask a tax adviser about what you really owe.

---

## Word list

| Word | Meaning |
|---|---|
| Income received | Money that actually reached you |
| Income earned | Work you have billed, even if unpaid |
| Unpaid invoices | Money clients owe you |
| Cash & bank | Money you can use now |
| Reserve fund | Savings for slow months |
| Essential costs | Must-pay monthly costs (rent, bills, food) |
| Safe to spend | Flexible money left after bills, tax and saving |
| Budget | A spending limit for a category |
| Forecast | An estimate of coming income |
| Overdue | An invoice past its due date and still unpaid |
