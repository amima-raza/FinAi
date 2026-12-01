"""Income smoothing: reserve fund plan, transfers and simulation."""
from flask import Blueprint, g, render_template, request

from .. import accounting as acc
from .. import planner
from ..db import get_db
from ..money import from_cents, month_label, to_cents, today
from ..smoothing import simulate
from .helpers import back, form_cents, login_required, run_action

bp = Blueprint("smoothing", __name__, url_prefix="/smoothing")


@bp.route("/")
@login_required
def index():
    conn = get_db()
    user = g.user
    plan = planner.current_plan(conn, g.uid)

    # --- Simulation on the user's own history -----------------------------
    months, incomes, _ = planner.income_history(conn, g.uid, "cash")
    months, incomes = months[-24:], incomes[-24:]
    try:
        sim_baseline = to_cents(request.args["baseline"]) if request.args.get("baseline") else plan["baseline"]
        start_reserve = to_cents(request.args["start_reserve"]) if request.args.get("start_reserve") else \
            user["opening_reserve_cents"]
    except ValueError:
        sim_baseline, start_reserve = plan["baseline"], user["opening_reserve_cents"]
    sim = simulate(incomes, sim_baseline, start_reserve, user["tax_rate_pct"],
                   [month_label(m) for m in months]) if incomes else None

    # --- What-if scenario with typed-in incomes ----------------------------
    scenario_text = request.args.get("scenario", "1000, 200, 1200, 400, 900, 300")
    scenario, scenario_error = None, None
    try:
        values = [to_cents(v) for v in scenario_text.replace(";", ",").split(",") if v.strip()]
        sc_base = to_cents(request.args.get("sc_baseline") or "600")
        sc_res = to_cents(request.args.get("sc_reserve") or "300")
        if values:
            scenario = simulate(values, sc_base, sc_res, 0)
            scenario["baseline_input"] = from_cents(sc_base)
            scenario["reserve_input"] = from_cents(sc_res)
    except ValueError as e:
        scenario_error = str(e)

    transfers = conn.execute("SELECT * FROM reserve_transfers WHERE user_id=? ORDER BY date DESC, id DESC LIMIT 50",
                             (g.uid,)).fetchall()

    def chart_of(result, labels):
        return {
            "labels": labels,
            "income": [from_cents(r["net"]) for r in result["rows"]],
            "pay": [from_cents(r["pay"]) for r in result["rows"]],
            "reserve": [from_cents(r["reserve"]) for r in result["rows"]],
        }

    charts = {}
    if sim:
        charts["sim"] = chart_of(sim, [r["label"] for r in sim["rows"]])
    if scenario:
        charts["scenario"] = chart_of(scenario, [r["label"] for r in scenario["rows"]])

    return render_template("smoothing.html", plan=plan, sim=sim, sim_baseline=sim_baseline,
                           start_reserve=start_reserve, scenario=scenario, scenario_text=scenario_text,
                           scenario_error=scenario_error, transfers=transfers, charts=charts,
                           today=today().isoformat())


@bp.route("/transfer", methods=["POST"])
@login_required
def transfer():
    f = request.form
    direction = f.get("direction")
    msg = ("Moved to your reserve fund. This is a transfer between your own accounts, not an expense."
           if direction == "deposit" else "Withdrawn from your reserve fund into cash.")
    run_action(lambda c: acc.save_reserve_transfer(c, g.uid, direction, f.get("date") or today().isoformat(),
                                                   form_cents("amount"), f.get("note", "").strip()), msg)
    return back("smoothing.index")


@bp.route("/transfer/<int:transfer_id>/delete", methods=["POST"])
@login_required
def delete_transfer(transfer_id):
    run_action(lambda c: acc.delete_reserve_transfer(c, g.uid, transfer_id), "Transfer deleted.")
    return redirect(url_for("smoothing.index"))
