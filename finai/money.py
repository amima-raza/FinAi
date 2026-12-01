"""
money.py - small helpers for money and dates.

Amounts are kept as integer cents inside the program and database.
They are converted to/from normal decimal numbers only for display and forms.
"""
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def to_cents(value):
    """'12.34' -> 1234. Raises ValueError for invalid or negative input."""
    if value is None or str(value).strip() == "":
        raise ValueError("Amount is required.")
    try:
        d = Decimal(str(value).replace(",", "").strip())
    except InvalidOperation:
        raise ValueError(f"'{value}' is not a valid amount.")
    if d < 0:
        raise ValueError("Amount cannot be negative.")
    return int((d * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def from_cents(cents):
    """1234 -> 12.34 (float, for charts and calculations shown to the user)."""
    return round((cents or 0) / 100.0, 2)


CURRENCY_SYMBOLS = {"USD": "$", "EUR": "€", "GBP": "£", "PKR": "Rs ", "INR": "₹", "AUD": "A$", "CAD": "C$"}


def fmt(cents, currency="USD"):
    """Format cents as money text, e.g. 123456 -> '$1,234.56'."""
    cents = cents or 0
    sign = "-" if cents < 0 else ""
    sym = CURRENCY_SYMBOLS.get(currency, currency + " ")
    return f"{sign}{sym}{abs(cents) / 100:,.2f}"


def parse_date(value):
    """'2026-03-15' -> date. Raises ValueError for invalid input."""
    try:
        return datetime.strptime(str(value).strip(), "%Y-%m-%d").date()
    except (TypeError, ValueError):
        raise ValueError(f"'{value}' is not a valid date (use YYYY-MM-DD).")


def month_key(d):
    """date(2026, 3, 15) or '2026-03-15' -> '2026-03'."""
    if isinstance(d, str):
        return d[:7]
    return d.strftime("%Y-%m")


def month_range(start_key, end_key):
    """All month keys from start to end inclusive: '2026-01','2026-02',..."""
    y, m = int(start_key[:4]), int(start_key[5:7])
    ey, em = int(end_key[:4]), int(end_key[5:7])
    out = []
    while (y, m) <= (ey, em):
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def add_months(key, n):
    y, m = int(key[:4]), int(key[5:7])
    total = y * 12 + (m - 1) + n
    return f"{total // 12:04d}-{total % 12 + 1:02d}"


def month_label(key):
    """'2026-03' -> 'Mar 2026'."""
    return date(int(key[:4]), int(key[5:7]), 1).strftime("%b %Y")


def month_bounds(key):
    """'2026-02' -> ('2026-02-01', '2026-02-28')."""
    first = f"{key}-01"
    nxt = add_months(key, 1)
    last_day = (date(int(nxt[:4]), int(nxt[5:7]), 1).toordinal() - 1)
    return first, date.fromordinal(last_day).isoformat()


def today():
    return date.today()
