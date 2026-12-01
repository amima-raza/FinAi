"""
forecasting.py - lightweight income forecasting (no machine learning).

Methods
-------
1. Simple Moving Average (SMA)
       forecast = (x[t-n+1] + ... + x[t]) / n
   The average of the last n months. Every month in the window counts equally.

2. Exponential Moving Average (EMA)
       ema[0] = x[0]
       ema[t] = alpha * x[t] + (1 - alpha) * ema[t-1]
       forecast = ema[last]
   Recent months get more weight. alpha between 0 and 1: a higher alpha reacts
   faster to changes, a lower alpha is smoother.

3. Naive (benchmark only): forecast = last month's value.
   A forecasting method is only useful if it beats this simple rule.

Both SMA and EMA give a FLAT forecast: the same value for every future month.

How accuracy is measured (walk-forward backtest)
------------------------------------------------
For every past month t (after a minimum history), we pretend we are at the
start of month t, forecast it using ONLY earlier months, and compare with what
really happened:
    MAE  = average of |forecast - actual|            (in money)
    RMSE = sqrt(average of (forecast - actual)^2)    (punishes big misses)
    MAPE = average of |forecast - actual| / actual   (%, months with actual=0 skipped)
    Bias = average of (forecast - actual)            (+ means over-forecasting)
These numbers only describe the history they were computed on. With a short or
synthetic history they are NOT evidence of real-world accuracy.
"""
import math

MIN_HISTORY = 3   # months needed before we trust a forecast at all


def sma(values, window):
    if not values:
        return 0.0
    w = values[-window:] if window > 0 else values
    return sum(w) / len(w)


def ema_series(values, alpha):
    out = []
    for i, x in enumerate(values):
        out.append(x if i == 0 else alpha * x + (1 - alpha) * out[-1])
    return out


def ema(values, alpha):
    s = ema_series(values, alpha)
    return s[-1] if s else 0.0


def naive(values):
    return values[-1] if values else 0.0


def predict(values, method, window=3, alpha=0.5):
    if method == "sma":
        return sma(values, window)
    if method == "ema":
        return ema(values, alpha)
    if method == "naive":
        return naive(values)
    raise ValueError(f"Unknown method {method}")


def backtest(values, method, window=3, alpha=0.5, min_history=MIN_HISTORY):
    """One-step-ahead walk-forward test. Returns error statistics."""
    points = []
    for t in range(min_history, len(values)):
        pred = predict(values[:t], method, window, alpha)
        points.append({"index": t, "predicted": pred, "actual": values[t]})
    n = len(points)
    if n == 0:
        return {"method": method, "n": 0, "mae": None, "rmse": None, "mape": None,
                "bias": None, "points": []}
    errors = [p["predicted"] - p["actual"] for p in points]
    mae = sum(abs(e) for e in errors) / n
    rmse = math.sqrt(sum(e * e for e in errors) / n)
    pct = [abs(p["predicted"] - p["actual"]) / p["actual"] for p in points if p["actual"] > 0]
    mape = (sum(pct) / len(pct) * 100) if pct else None
    bias = sum(errors) / n
    return {"method": method, "n": n, "mae": mae, "rmse": rmse, "mape": mape,
            "bias": bias, "points": points}


def build_forecast(values, method="ema", window=3, alpha=0.5, horizon=3):
    """
    values: monthly income history (oldest first), in cents.
    Returns the forecast for the next `horizon` months, a rough range, and
    backtest statistics for SMA, EMA and the naive benchmark.
    """
    n = len(values)
    result = {
        "n_months": n, "method": method, "window": window, "alpha": alpha,
        "enough_data": n >= MIN_HISTORY, "point": None, "low": None, "high": None,
        "future": [], "fitted": [], "tests": {}, "best": None, "message": "",
    }
    if n == 0:
        result["message"] = "No income history yet. Record some income to get a forecast."
        return result

    point = predict(values, method, window, alpha)
    result["point"] = round(point)

    # Fitted line: what the method would have predicted for each past month
    fitted = [None]
    for t in range(1, n):
        fitted.append(round(predict(values[:t], method, window, alpha)))
    result["fitted"] = fitted

    tests = {m: backtest(values, m, window, alpha) for m in ("sma", "ema", "naive")}
    result["tests"] = tests
    chosen = tests[method]
    if chosen["n"] >= 2:
        spread = chosen["rmse"]
        result["low"] = max(0, round(point - spread))
        result["high"] = round(point + spread)
        best = min(tests.values(), key=lambda t: t["mae"])
        result["best"] = best["method"]
    result["future"] = [round(point)] * horizon

    if n < MIN_HISTORY:
        result["message"] = (f"Only {n} month(s) of history. The estimate is based on "
                             f"very limited records - treat it as a rough guide.")
    elif chosen["n"] < 6:
        result["message"] = (f"Accuracy is measured on only {chosen['n']} past month(s); "
                             "the numbers will become more meaningful as history grows.")
    return result


def std_dev(values):
    if len(values) < 2:
        return 0.0
    m = sum(values) / len(values)
    return math.sqrt(sum((v - m) ** 2 for v in values) / (len(values) - 1))


def coefficient_of_variation(values):
    """Std dev / mean: how volatile income is (0 = perfectly stable)."""
    if not values:
        return None
    m = sum(values) / len(values)
    return std_dev(values) / m if m else None
