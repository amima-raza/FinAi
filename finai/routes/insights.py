"""Data & insights page: datasets used, real vs synthetic vs demo data."""
import json
import os

from flask import Blueprint, g, render_template

from .. import planner
from ..db import get_db
from .helpers import login_required

bp = Blueprint("insights", __name__, url_prefix="/insights")

STATS_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "market_stats.json")


def load_stats():
    try:
        with open(STATS_PATH, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


@bp.route("/")
@login_required
def index():
    stats = load_stats()
    conn = get_db()
    plan = planner.current_plan(conn, g.uid)
    months, incomes, series = planner.income_history(conn, g.uid, "cash")
    recent = series[-6:]
    inc = sum(s["cash_income"] for s in recent)
    exp = sum(s["expenses"] for s in recent)
    my_ratio = exp / inc if inc else None
    return render_template("insights.html", stats=stats, my_ratio=my_ratio, plan=plan, n_recent=len(recent))
