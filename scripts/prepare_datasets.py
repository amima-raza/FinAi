"""
prepare_datasets.py
-------------------
Reads the two PUBLIC datasets in Data/public/ and writes a small summary
(finai/data/market_stats.json) for the "Data & Insights" page.
See Data/public/SOURCES.md for citations and licences.

  1. Online Labour Index (real): monthly freelance-demand index. Used to test
     the app's SMA and EMA formulas on a REAL time series.
  2. BLS Consumer Expenditure Survey 2025 (real): spending of self-employed
     households. Used as a rough benchmark of spending shares.

Run it with:   .venv\\Scripts\\python scripts\\prepare_datasets.py
"""
import csv
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timezone

from openpyxl import load_workbook

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from finai.forecasting import backtest  # noqa: E402  (same code the app uses)
from finai.money import month_label     # noqa: E402

PUBLIC = os.path.join(ROOT, "Data", "public")
OUT = os.path.join(ROOT, "finai", "data", "market_stats.json")

SMA_WINDOW = 3     # the app's defaults, fixed in advance (not tuned to this data)
EMA_ALPHA = 0.5
LAST_FULL_MONTH = "2024-07"


def summarise_oli(path):
    daily = defaultdict(list)
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["occupation"] == "Total" and row["status"] == "new":
                daily[row["date"][:7]].append(float(row["count"]))
    months = [m for m in sorted(daily) if m <= LAST_FULL_MONTH]
    values = [sum(daily[m]) / len(daily[m]) for m in months]

    tests = []
    for key, name in [("sma", f"SMA (n={SMA_WINDOW})"), ("ema", f"EMA (alpha={EMA_ALPHA})"),
                      ("naive", "Naive (last month)")]:
        t = backtest(values, key, SMA_WINDOW, EMA_ALPHA)
        tests.append({"method": key, "name": name, "n": t["n"], "mae": round(t["mae"], 2),
                      "rmse": round(t["rmse"], 2), "mape": round(t["mape"], 2),
                      "bias": round(t["bias"], 2)})
    return {
        "months": len(months),
        "first": month_label(months[0]),
        "last": month_label(months[-1]),
        "labels": [month_label(m) for m in months],
        "values": [round(v, 1) for v in values],
        "min": round(min(values), 1),
        "max": round(max(values), 1),
        "tests": tests,
        "best": min(tests, key=lambda t: t["mae"])["method"],
    }


# BLS row label -> name shown in the app. Each is followed by "Mean" in the sheet.
BLS_ROWS = {
    "Average annual expenditures": "total",
    "Food": "Food",
    "Housing": "Housing (incl. utilities)",
    "Utilities, fuels, and public services": "Utilities",
    "Transportation": "Transportation",
    "Healthcare": "Healthcare",
    "Entertainment": "Entertainment",
    "Apparel and services": "Clothing",
    "Education": "Education",
}


def summarise_bls(path):
    ws = load_workbook(path, read_only=True, data_only=True).worksheets[0]
    rows = [[c for c in r] for r in ws.iter_rows(values_only=True)]
    header = next(r for r in rows if r and str(r[0]).strip() == "Item")
    names = [" ".join(str(c).split()).replace("- ", "-") for c in header]
    all_col = next(i for i, n in enumerate(names) if n.startswith("All consumer"))
    se_col = next(i for i, n in enumerate(names) if n.startswith("Self-employed"))

    found = {}
    income = self_emp_income = households = None
    current = None
    for r in rows:
        label = str(r[0]).strip() if r and r[0] is not None else ""
        if label.startswith("Number of consumer units"):
            households = {"all": float(r[all_col]), "self": float(r[se_col])}
        elif label == "Mean" and current:
            pair = {"all": float(r[all_col]), "self": float(r[se_col])}
            if current in BLS_ROWS and BLS_ROWS[current] not in found:
                found[BLS_ROWS[current]] = pair
            elif current == "Income before taxes" and income is None:
                income = pair
            elif current == "Self-employment income":
                self_emp_income = pair
            current = None
        elif label and label not in ("Share", "SE", "RSE"):
            current = label

    missing = set(BLS_ROWS.values()) - set(found)
    if missing or income is None or households is None:
        raise ValueError(f"BLS table layout not recognised, missing: {missing}")
    total = found.pop("total")
    categories = [{
        "name": name,
        "self": v["self"], "all": v["all"],
        "self_share": v["self"] / total["self"], "all_share": v["all"] / total["all"],
    } for name, v in found.items()]
    return {
        "year": 2025,
        "households_thousands": households,
        "income": income,
        "self_employment_income": self_emp_income,
        "expenditure": total,
        "categories": categories,
    }


def main():
    result = {"generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}
    for key, name, fn in [("oli", "oli_daily_2024-09-02.csv", summarise_oli),
                          ("bls", "bls_cex_occupation_2025.xlsx", summarise_bls)]:
        path = os.path.join(PUBLIC, name)
        if not os.path.exists(path):
            print(f"[skip] {name} not found in Data/public/")
            continue
        print(f"[read] {name} ...")
        result[key] = fn(path)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print(f"[done] wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
