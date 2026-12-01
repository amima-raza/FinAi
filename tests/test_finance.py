"""Forecasting, smoothing and budget variance calculations."""
import math

import pytest

from finai import accounting as acc
from finai import budgeting
from finai.forecasting import backtest, build_forecast, coefficient_of_variation, ema, ema_series, sma
from finai.smoothing import allocation_plan, simulate
from tests.conftest import account_id


def test_sma():
    assert sma([100, 200, 300, 400], 3) == 300
    assert sma([100, 200], 3) == 150          # fewer values than window -> average all


def test_ema_formula():
    # ema0 = 100; ema1 = .5*200 + .5*100 = 150; ema2 = .5*0 + .5*150 = 75
    assert ema_series([100, 200, 0], 0.5) == [100, 150, 75]
    assert ema([100, 200, 0], 0.5) == 75


def test_backtest_walk_forward():
    values = [100, 100, 100, 200, 100]
    t = backtest(values, "naive", min_history=3)
    # forecasts: t=3 -> 100 (actual 200, err -100); t=4 -> 200 (actual 100, err +100)
    assert t["n"] == 2
    assert t["mae"] == 100
    assert t["bias"] == 0
    assert t["rmse"] == 100
    assert t["mape"] == pytest.approx((0.5 + 1.0) / 2 * 100)


def test_build_forecast_limited_data_message():
    fc = build_forecast([50000, 20000], "sma", 3)
    assert not fc["enough_data"]
    assert "limited" in fc["message"]
    assert fc["point"] == 35000
    assert build_forecast([], "ema")["point"] is None


def test_build_forecast_range_and_best():
    values = [100000, 20000, 120000, 40000, 90000, 30000, 110000, 50000]
    fc = build_forecast(values, "ema", 3, 0.5)
    assert fc["low"] <= fc["point"] <= fc["high"]
    assert fc["best"] in ("sma", "ema", "naive")
    assert len(fc["future"]) == 3


def test_coefficient_of_variation():
    assert coefficient_of_variation([100, 100, 100]) == 0
    assert coefficient_of_variation([0, 200]) == pytest.approx(math.sqrt(20000) / 100)


def test_smoothing_report_example():
    """Report example: $1,000 then $200. Baseline $600 -> pay is $600 both months."""
    sim = simulate([100000, 20000], baseline=60000, start_reserve=0)
    r1, r2 = sim["rows"]
    assert (r1["deposit"], r1["pay"], r1["reserve"]) == (40000, 60000, 40000)
    assert (r2["withdraw"], r2["pay"], r2["reserve"]) == (40000, 60000, 0)
    assert sim["summary"]["smoothed_std"] == 0
    assert sim["summary"]["shortfall_months"] == 0


def test_smoothing_shortfall_when_reserve_empty():
    sim = simulate([20000], baseline=60000, start_reserve=10000)
    r = sim["rows"][0]
    assert r["withdraw"] == 10000 and r["shortfall"] == 30000 and r["reserve"] == 0


def test_smoothing_with_tax():
    sim = simulate([100000], baseline=50000, start_reserve=0, tax_rate_pct=10)
    r = sim["rows"][0]
    assert r["tax"] == 10000 and r["net"] == 90000 and r["deposit"] == 40000


def test_allocation_plan_steps():
    p = allocation_plan(cash=150000, income_this_month=120000, essentials_remaining=40000,
                        reserve_balance=20000, reserve_target=200000, baseline=80000,
                        savings_rule_pct=10, tax_rate_pct=0)
    # surplus above baseline = 40000 > savings rule 12000 -> suggest 40000
    assert p["suggested_saving"] == 40000
    assert p["safe_to_spend"] == 150000 - 40000 - 40000
    assert p["shortfall"] == 0


def test_allocation_plan_shortfall_uses_reserve():
    p = allocation_plan(cash=10000, income_this_month=0, essentials_remaining=30000,
                        reserve_balance=15000, reserve_target=90000, baseline=50000,
                        savings_rule_pct=20, tax_rate_pct=0)
    assert p["suggested_saving"] == 0 and p["safe_to_spend"] == 0
    assert p["shortfall"] == 20000 and p["reserve_cover"] == 15000 and p["uncovered"] == 5000


def test_allocation_plan_target_reached_only_rule():
    p = allocation_plan(cash=200000, income_this_month=150000, essentials_remaining=0,
                        reserve_balance=100000, reserve_target=90000, baseline=50000,
                        savings_rule_pct=10, tax_rate_pct=0)
    assert p["suggested_saving"] == 15000


def test_budget_variance(conn, uid):
    acc.set_opening_balances(conn, uid, 100000, 0, "2026-05-01")
    dining = account_id(conn, uid, "Dining & Entertainment")
    groceries = account_id(conn, uid, "Groceries")
    rent = account_id(conn, uid, "Rent")
    budgeting.save_budgets(conn, uid, "2026-05", {dining: 5000, groceries: 20000, rent: 35000})
    acc.save_transaction(conn, uid, "expense", "2026-05-03", dining, 6500)       # over by 15
    acc.save_transaction(conn, uid, "expense", "2026-05-04", groceries, 17000)   # 85% -> near
    acc.save_transaction(conn, uid, "expense", "2026-05-05", rent, 10000)        # ok
    acc.save_reserve_transfer(conn, uid, "deposit", "2026-05-06", 10000)        # must NOT count
    br = budgeting.budget_report(conn, uid, "2026-05")
    rows = {r["name"]: r for r in br["rows"]}
    assert rows["Dining & Entertainment"]["variance"] == 1500
    assert rows["Dining & Entertainment"]["status"] == "over"
    assert rows["Groceries"]["variance"] == -3000 and rows["Groceries"]["status"] == "near"
    assert rows["Rent"]["status"] == "ok"
    assert br["total_budget"] == 60000
    assert br["total_actual"] == 33500
    assert br["total_variance"] == 33500 - 60000


def test_copy_budgets(conn, uid):
    rent = account_id(conn, uid, "Rent")
    budgeting.save_budgets(conn, uid, "2026-05", {rent: 35000})
    assert budgeting.copy_previous(conn, uid, "2026-06") == 1
    assert budgeting.budget_report(conn, uid, "2026-06")["total_budget"] == 35000
