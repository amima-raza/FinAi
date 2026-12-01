"""
FINAI - Freelancer Income Smoother & Budget Predictor.

create_app() builds the Flask application:
  * loads configuration
  * creates the SQLite database (instance/finai.db) if needed
  * registers all page modules ("blueprints") from finai/routes/
"""
import os
import secrets

from flask import Flask, abort, g, request, session

from . import db
from .demo_data import ensure_demo_users, sample_count
from .money import fmt, from_cents, month_label


def create_app(test_config=None):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    instance = os.path.join(root, "instance")
    app = Flask(__name__, instance_path=instance)
    app.config.update(
        DATABASE=os.path.join(instance, "finai.db"),
        SECRET_KEY=os.environ.get("FINAI_SECRET_KEY") or _load_or_create_secret(instance),
        WTF_CSRF=True,
        SEED_DEMO=None,   # None = create sample users unless testing
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    seed = app.config["SEED_DEMO"]
    if seed or (seed is None and not app.config.get("TESTING")):
        conn = db.connect(app.config["DATABASE"])
        ensure_demo_users(conn)
        conn.close()
    _register_template_helpers(app)
    _register_security(app)

    from .routes import auth, books, budgets, dashboard, forecast, insights, invoices, reports, settings, smoothing, start, transactions
    for bp in (auth.bp, dashboard.bp, transactions.bp, invoices.bp, books.bp, forecast.bp,
               smoothing.bp, budgets.bp, reports.bp, settings.bp, insights.bp, start.bp):
        app.register_blueprint(bp)
    return app


def _load_or_create_secret(instance):
    """Keep a random secret key in instance/secret_key so logins survive restarts."""
    os.makedirs(instance, exist_ok=True)
    path = os.path.join(instance, "secret_key")
    if not os.path.exists(path):
        with open(path, "w") as f:
            f.write(secrets.token_hex(32))
    with open(path) as f:
        return f.read().strip()


def _register_template_helpers(app):
    @app.template_filter("money")
    def money_filter(cents):
        currency = g.user["currency"] if g.get("user") else "USD"
        return fmt(cents, currency)

    @app.template_filter("num")
    def num_filter(cents):
        return from_cents(cents)

    @app.template_filter("monthlabel")
    def month_label_filter(key):
        return month_label(key) if key else ""

    @app.template_filter("pct")
    def pct_filter(value, digits=0):
        return "–" if value is None else f"{value * 100:.{digits}f}%"

    # A global (not a context variable) so imported macros can use it too.
    app.jinja_env.globals["csrf_token"] = _csrf_token

    @app.context_processor
    def inject():
        user = g.get("user")
        sample_loaded = bool(user is not None and not user["is_demo"] and sample_count(db.get_db(), user["id"]))
        return {"current_user": user, "sample_loaded": sample_loaded}


def _csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


def _register_security(app):
    @app.before_request
    def csrf_protect():
        # Every form includes a hidden csrf_token; reject POSTs without the right one.
        if request.method == "POST" and app.config.get("WTF_CSRF", True):
            token = request.form.get("csrf_token")
            if not token or token != session.get("csrf"):
                abort(400, "Invalid or missing form token. Please reload the page and try again.")
