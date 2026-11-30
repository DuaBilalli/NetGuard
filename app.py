"""
NetGuard – Prototip demonstrues
===============================

Aplikacioni Flask që shërben faqet e prototipit dhe një API të vogël JSON.
Të gjitha të dhënat vijnë nga `simulator.py` – asgjë nuk lidhet me rrjet real.

Nisja:
    pip install -r requirements.txt
    python app.py
Pastaj hapni http://127.0.0.1:5000
"""

from flask import Flask, abort, jsonify, redirect, render_template, request, url_for
from markupsafe import Markup

import simulator as sim

app = Flask(__name__)
app.json.ensure_ascii = False   # shkronjat ë/ç të shfaqen drejt në JSON

# Nëse aplikacioni niset me `flask run` (jo me `python app.py`), krijo databazën
if not sim.DB_PATH.exists():
    sim.init_db()

DEMO_LOCATION_ID = 1      # "Market Demo, Prishtinë"
MULTI_BUSINESS_ID = 2     # "Barnatore Demo" me 2 lokacione (paketa Pro)

TEAM = ["Dua Bilalli", "Pranvera Gashi", "Rrezon Ibishi", "Ruvejda Hamza", "Sara Kyçyku"]

PACKAGES = [
    {
        "name": "Bazë", "price": "15", "period": "/muaj", "devices": "Deri në 5 pajisje",
        "ideal": "Kafene dhe dyqane të vogla",
        "features": ["Monitorim 24/7 i internetit", "Lajmërime në Viber & SMS",
                     "Diagnozë: rrymë / ISP / pajisje", "Historik 30 ditë"],
    },
    {
        "name": "Standard", "price": "29", "period": "/muaj", "devices": "Deri në 15 pajisje",
        "ideal": "Markete, barnatore, zyre", "popular": True,
        "features": ["Gjithçka nga paketa Bazë", "Monitorim i arkës fiskale dhe POS-it",
                     "Raport mujor për ISP-në (PDF)", "Historik 12 muaj"],
    },
    {
        "name": "Pro", "price": "49", "period": "/muaj", "devices": "Deri në 40 pajisje",
        "ideal": "Biznese me disa lokacione",
        "features": ["Gjithçka nga paketa Standard", "Shumë lokacione në një panel",
                     "Lajmërime për disa persona (menaxherë)", "Raport për çdo lokacion",
                     "Mbështetje me prioritet"],
    },
    {
        "name": "NetGuard Care", "price": "99–149", "period": "/muaj", "devices": "Monitorim + ekipi ynë IT",
        "ideal": "Biznese pa staf IT", "care": True,
        "features": ["Gjithçka nga paketa Pro", "Ekipi ynë reagon në distancë",
                     "Vizita në terren sipas nevojës", "Konfigurim i routerit, kamerave, printerëve",
                     "Raport mujor i gjendjes IT"],
    },
]


# ---------------------------------------------------------------------------
# Ndihmëse
# ---------------------------------------------------------------------------

def _location_arg(default=DEMO_LOCATION_ID):
    """Lexon ?lokacioni=ID nga URL-ja; kthen default nëse mungon ose s'ekziston."""
    try:
        loc_id = int(request.args.get("lokacioni", default))
    except ValueError:
        return default
    valid = {loc["id"] for loc in sim.list_locations()}
    return loc_id if loc_id in valid else default


def icon(name, cls=""):
    """Ikonë SVG nga sprite-i static/img/icons.svg – përdoret në template si {{ icon('bell') }}."""
    href = url_for("static", filename="img/icons.svg") + "#" + name
    return Markup(f'<svg class="icon {cls}" aria-hidden="true"><use href="{href}"></use></svg>')


app.jinja_env.globals["icon"] = icon


@app.context_processor
def inject_globals():
    """Variabla të disponueshme në çdo template."""
    current = _location_arg()
    return {
        "all_locations": sim.list_locations(),
        "team": TEAM,
        "current_location_id": current,
        "active_alerts_count": sim.active_alert_count(current),
    }


# ---------------------------------------------------------------------------
# Faqet
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/paneli")
def dashboard():
    status = sim.location_status(_location_arg())
    return render_template("dashboard.html", status=status)


@app.route("/lajmerimet")
def alerts():
    # Parazgjedhje: lokacioni aktual; me ?te_gjitha=1 -> të gjitha lokacionet
    loc_id = _location_arg()
    show_all = request.args.get("te_gjitha") == "1"
    location_alerts = sim.list_alerts(loc_id)
    items = sim.list_alerts() if show_all else location_alerts
    return render_template("alerts.html", alerts=items, show_all=show_all,
                           feed=sim.viber_feed(location_alerts),
                           status=sim.location_status(loc_id))


@app.route("/raporti")
def report():
    return render_template("report.html", report=sim.monthly_report(_location_arg()))


@app.route("/raporti/isp")
def report_isp():
    """Faqe e përshtatur për printim – 'Ruaj si PDF' nga shfletuesi."""
    return render_template("report_isp.html", report=sim.monthly_report(_location_arg()),
                           auto_print=request.args.get("print") == "1")


@app.route("/paketat")
def packages():
    return render_template("packages.html", packages=PACKAGES)


@app.route("/lokacionet")
def locations():
    business = sim.get_business(MULTI_BUSINESS_ID)
    return render_template("locations.html", business=business,
                           overview=sim.business_overview(MULTI_BUSINESS_ID))


@app.route("/rivendos", methods=["POST"])
def reset_demo():
    """Rikrijon të dhënat demo (butoni në fund të faqes)."""
    sim.init_db()
    return redirect(request.referrer or url_for("index"))


# ---------------------------------------------------------------------------
# API JSON (përdoret nga JavaScript-i për përditësim "live")
# ---------------------------------------------------------------------------

@app.route("/api/status")
def api_status():
    return jsonify(sim.location_status(_location_arg()))


@app.route("/api/lokacionet")
def api_locations():
    return jsonify(sim.business_overview(MULTI_BUSINESS_ID))


@app.route("/api/simulo", methods=["POST"])
def api_simulate():
    data = request.get_json(silent=True) or {}
    scenario = data.get("scenario")
    if scenario not in sim.SCENARIOS:
        abort(400, "Skenar i panjohur")
    try:
        loc_id = int(data.get("lokacioni", DEMO_LOCATION_ID))
        notification = sim.simulate(loc_id, scenario)
    except (KeyError, ValueError):
        abort(404, "Lokacioni nuk ekziston")
    return jsonify({"notification": notification, "status": sim.location_status(loc_id)})


# ---------------------------------------------------------------------------

if __name__ == "__main__":
    sim.init_db()   # të dhëna të freskëta demo në çdo nisje
    print("\n  NetGuard (prototip) po punon në: http://127.0.0.1:5000\n")
    app.run(debug=True, port=5000)
