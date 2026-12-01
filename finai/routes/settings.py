"""User settings, opening balances and chart of accounts."""
from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from .. import accounting as acc
from ..db import get_db
from ..demo_data import create_demo_user
from ..money import CURRENCY_SYMBOLS, to_cents, today
from .helpers import login_required, run_action

bp = Blueprint("settings", __name__, url_prefix="/settings")


def _num(name, lo, hi):
    try:
        v = float(request.form.get(name, ""))
    except ValueError:
        raise ValueError(f"{name.replace('_', ' ').capitalize()} must be a number.")
    if not lo <= v <= hi:
        raise ValueError(f"{name.replace('_', ' ').capitalize()} must be between {lo} and {hi}.")
    return v


@bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    conn = get_db()
    if request.method == "POST":
        f = request.form

        def action(c):
            baseline = f.get("baseline", "").strip()
            method = f.get("forecast_method")
            if method not in ("sma", "ema"):
                raise ValueError("Unknown forecast method.")
            c.execute(
                "UPDATE users SET name=?, currency=?, tax_rate_pct=?, savings_rule_pct=?, reserve_target_months=?, "
                "baseline_income_cents=?, forecast_method=?, forecast_window=?, ema_alpha=? WHERE id=?",
                (f.get("name", "").strip() or g.user["name"], f.get("currency", "USD"),
                 _num("tax_rate_pct", 0, 60), _num("savings_rule_pct", 0, 100),
                 _num("reserve_target_months", 0, 24), to_cents(baseline) if baseline else None,
                 method, int(_num("forecast_window", 1, 12)), _num("ema_alpha", 0.05, 0.95), g.uid))
        run_action(action, "Settings saved.")
        return redirect(url_for("settings.index"))
    accounts = acc.list_accounts(conn, g.uid)
    return render_template("settings.html", accounts=accounts, currencies=list(CURRENCY_SYMBOLS))


@bp.route("/opening", methods=["POST"])
@login_required
def opening():
    f = request.form
    run_action(lambda c: acc.set_opening_balances(c, g.uid, to_cents(f.get("cash") or 0),
                                                  to_cents(f.get("reserve") or 0),
                                                  f.get("date") or today().isoformat()),
               "Opening balances updated (journal entry re-posted).")
    return redirect(url_for("settings.index"))


@bp.route("/accounts", methods=["POST"])
@login_required
def accounts():
    """Add a category, rename one, or toggle 'essential'."""
    f = request.form

    def action(c):
        if f.get("action") == "add":
            kind = f.get("type")
            if kind not in ("income", "expense"):
                raise ValueError("Category type must be income or expense.")
            name = f.get("name", "").strip()
            if not name:
                raise ValueError("Category name is required.")
            prefix = "4" if kind == "income" else "5"
            codes = [int(a["code"]) for a in acc.list_accounts(c, g.uid, [kind])]
            code = str(max(codes + [int(prefix + "000")]) + 10)
            c.execute("INSERT INTO accounts (user_id, code, name, type, is_essential) VALUES (?, ?, ?, ?, ?)",
                      (g.uid, code, name, kind, 1 if f.get("essential") else 0))
        else:
            for a in acc.list_accounts(c, g.uid):
                new_name = f.get(f"name_{a['id']}")
                if new_name is not None and new_name.strip():
                    c.execute("UPDATE accounts SET name=? WHERE id=? AND user_id=?",
                              (new_name.strip(), a["id"], g.uid))
                if a["type"] == "expense":
                    c.execute("UPDATE accounts SET is_essential=? WHERE id=? AND user_id=?",
                              (1 if f.get(f"essential_{a['id']}") else 0, a["id"], g.uid))
    run_action(action, "Categories updated.")
    return redirect(url_for("settings.index") + "#accounts")


@bp.route("/reset-demo", methods=["POST"])
@login_required
def reset_demo():
    if not g.user["is_demo"]:
        flash("Only the demo account can be reset.", "danger")
        return redirect(url_for("settings.index"))
    uid = create_demo_user(get_db(), g.user["email"])
    session["user_id"] = uid
    flash("Demo data regenerated.", "success")
    return redirect(url_for("dashboard.index"))
