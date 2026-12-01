"""Small helpers shared by the page modules."""
import functools

from flask import flash, g, redirect, request, session, url_for

from ..accounting import AccountingError
from ..db import get_db
from ..money import to_cents


def login_required(view):
    """Redirect to the login page if nobody is logged in; sets g.user and g.uid."""
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        uid = session.get("user_id")
        user = get_db().execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone() if uid else None
        if user is None:
            session.pop("user_id", None)
            return redirect(url_for("auth.login", next=request.path))
        g.user = user
        g.uid = user["id"]
        return view(*args, **kwargs)
    return wrapped


def run_action(action, success_message=None):
    """
    Run a database change inside a transaction.
    On success: commit and flash the success message. Returns True.
    On a validation error: roll back, flash the error. Returns False.
    """
    conn = get_db()
    try:
        action(conn)
        conn.commit()
        if success_message:
            flash(success_message, "success")
        return True
    except (AccountingError, ValueError) as e:
        conn.rollback()
        flash(str(e), "danger")
        return False


def form_cents(name, required=True):
    raw = request.form.get(name, "").strip()
    if raw == "" and not required:
        return None
    try:
        return to_cents(raw)
    except ValueError as e:
        raise ValueError(f"{name.replace('_', ' ').capitalize()}: {e}")


def back(default_endpoint, **kwargs):
    nxt = request.form.get("next") or request.args.get("next")
    if nxt and nxt.startswith("/") and not nxt.startswith("//"):
        return redirect(nxt)
    return redirect(url_for(default_endpoint, **kwargs))
