"""Login, registration, logout and one-click demo login."""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from .. import accounting as acc
from ..db import get_db
from ..demo_data import DEMO_EMAIL, PROFILES, create_demo_user
from ..money import to_cents, today

bp = Blueprint("auth", __name__)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            nxt = request.args.get("next", "")
            if nxt.startswith("/") and not nxt.startswith("//"):
                return redirect(nxt)
            return redirect(url_for("dashboard.index"))
        flash("Incorrect email or password.", "danger")
    return render_template("auth/login.html", samples=PROFILES)


@bp.route("/demo", methods=["POST"])
def demo():
    """Log in as the demo user, creating the synthetic demo data if needed."""
    conn = get_db()
    user = conn.execute("SELECT id FROM users WHERE email=?", (DEMO_EMAIL,)).fetchone()
    uid = user["id"] if user else create_demo_user(conn)
    session.clear()
    session["user_id"] = uid
    flash("You are using the demo account. All its data is synthetic (made up) for demonstration.", "info")
    return redirect(url_for("dashboard.index"))


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        f = request.form
        name = f.get("name", "").strip()
        email = f.get("email", "").strip().lower()
        password = f.get("password", "")
        currency = f.get("currency", "USD")
        error = None
        if not name or not email or "@" not in email:
            error = "Please enter your name and a valid email."
        elif len(password) < 6:
            error = "Password must be at least 6 characters."
        elif get_db().execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
            error = "An account with this email already exists."
        try:
            opening_cash = to_cents(f.get("opening_cash") or 0)
            opening_reserve = to_cents(f.get("opening_reserve") or 0)
        except ValueError as e:
            error = error or str(e)
        if error:
            flash(error, "danger")
            return render_template("auth/register.html", form=f)

        conn = get_db()
        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash, currency) VALUES (?, ?, ?, ?)",
            (name, email, generate_password_hash(password), currency),
        )
        uid = cur.lastrowid
        acc.create_default_accounts(conn, uid)
        acc.set_opening_balances(conn, uid, opening_cash, opening_reserve, today().isoformat())
        conn.commit()
        session.clear()
        session["user_id"] = uid
        flash("Welcome to FINAI! Start by recording income, invoices and expenses, then set your budgets.",
              "success")
        return redirect(url_for("dashboard.index"))
    return render_template("auth/register.html", form={})


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
