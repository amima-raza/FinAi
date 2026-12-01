"""Income forecasting page (SMA / EMA with backtest)."""
from flask import Blueprint, g, render_template, request

from .. import planner
from ..db import get_db
from ..money import from_cents
from .helpers import login_required

bp = Blueprint("forecast", __name__, url_prefix="/forecast")


@bp.route("/")
@login_required
def index():
    conn = get_db()
    user = g.user
    basis = request.args.get("basis", "cash")
    basis = basis if basis in ("cash", "accrual") else "cash"
    method = request.args.get("method", user["forecast_method"])
    method = method if method in ("sma", "ema") else "ema"
    window = max(1, min(12, request.args.get("window", user["forecast_window"], type=int)))
    alpha = request.args.get("alpha", user["ema_alpha"], type=float)
    alpha = max(0.05, min(0.95, alpha))

    fc = planner.forecast(conn, g.uid, basis, method, window, alpha)
    chart = {
        "labels": fc["labels"] + fc["future_labels"],
        "actual": [from_cents(v) for v in fc["history"]] + [None] * len(fc["future"]),
        "fitted": [from_cents(v) if v is not None else None for v in fc["fitted"]] + [None] * len(fc["future"]),
        "future": [None] * (len(fc["history"]) - 1) + ([from_cents(fc["history"][-1])] if fc["history"] else [])
                  + [from_cents(v) for v in fc["future"]],
        "low": [None] * len(fc["history"]) + [from_cents(fc["low"])] * len(fc["future"]) if fc["low"] is not None else [],
        "high": [None] * len(fc["history"]) + [from_cents(fc["high"])] * len(fc["future"]) if fc["high"] is not None else [],
    }
    # Backtest table points (for the chosen method)
    test = fc["tests"].get(method, {"points": []}) if fc["tests"] else {"points": []}
    bt_rows = [{"label": fc["labels"][p["index"]], "predicted": round(p["predicted"]), "actual": p["actual"],
                "error": round(p["predicted"] - p["actual"])} for p in test["points"]]
    return render_template("forecast.html", fc=fc, chart=chart, basis=basis, method=method, window=window,
                           alpha=alpha, bt_rows=bt_rows, saved=planner.saved_forecasts(conn, g.uid))
