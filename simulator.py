"""
NetGuard – Simulatori
=====================

Ky modul zëvendëson pajisjen reale NetGuard në këtë prototip.

Në produkt real, NetGuard Box (një pllakë ESP32 me modem 4G LTE të integruar,
p.sh. LilyGO T-A7670E, dhe bateri rezervë 18650) lidhet me rrjetin e biznesit
përmes Wi-Fi dhe bën ping routerin, arkën fiskale, POS-in, kamerat etj. 4G
përdoret vetëm gjatë ndërprerjeve për të raportuar në cloud, i cili pastaj
dërgon lajmërimin Viber/SMS. Këtu NUK bëhet asnjë skanim i rrjetit:

  * gjendja e pajisjeve ruhet në SQLite dhe ndryshohet vetëm nga butonat
    "Simulo problem" (funksioni `simulate`);
  * historiku i 30 ditëve të fundit gjenerohet me numra të rastësishëm, por me
    "seed" fiks, që demo të duket gjithmonë njësoj;
  * mesazhet Viber/SMS vetëm ruhen në databazë dhe shfaqen në ekran –
    nuk dërgohen kurrë.
"""

import random
import sqlite3
from contextlib import contextmanager
from datetime import datetime, time, timedelta
from pathlib import Path

# ---------------------------------------------------------------------------
# Konfigurimi
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "netguard.db"

SEED = 2026            # seed fiks -> të njëjtat të dhëna demo çdo herë
HISTORY_DAYS = 30      # sa ditë historik gjenerohen për raportin mujor
TIME_FMT = "%Y-%m-%d %H:%M:%S"

# Pajisjet tipike te një biznes i vogël: (emri, lloji, IP, a është kritike?)
DEVICE_TEMPLATE = [
    ("Router", "router", "192.168.1.1", True),
    ("Arka fiskale", "fiscal", "192.168.1.20", True),
    ("POS", "pos", "192.168.1.21", True),
    ("Printeri", "printer", "192.168.1.30", False),
    ("Kamera 1", "camera", "192.168.1.41", False),
    ("Kamera 2", "camera", "192.168.1.42", False),
    ("Kompjuteri", "pc", "192.168.1.50", False),
]

# Pajisjet që mund të "prishen" në historikun e gjeneruar
FAULTY_DEVICES = ["Arka fiskale", "POS", "Printeri", "Kamera 1", "Kamera 2", "Kompjuteri"]

# Emrat e ikonave (shih static/img/icons.svg)
DEVICE_ICONS = {
    "router": "router", "fiscal": "receipt", "pos": "credit-card",
    "printer": "printer", "camera": "video", "pc": "monitor",
}

# Tri shkaqet që NetGuard i dallon
CAUSES = {
    "rryme": {"label": "Rrymë", "icon": "zap"},
    "isp": {"label": "ISP", "icon": "globe"},
    "pajisje": {"label": "Pajisje", "icon": "wrench"},
}

STATUS_LABELS = {"online": "Punon", "warning": "Paralajmërim", "offline": "Nuk punon"}

# Bizneset demo. I dyti (me 2 lokacione) tregon paketën Pro.
BUSINESSES = [
    {
        "name": "Market Demo", "city": "Prishtinë", "kind": "Market", "package": "Standard",
        "locations": [
            {"name": "Market Demo", "short": "Prishtinë",
             "address": "Lagjja Dardania, Prishtinë", "plan": (50, 10)},
        ],
    },
    {
        "name": "Barnatore Demo", "city": "Prishtinë & Prizren", "kind": "Barnatore", "package": "Pro",
        "locations": [
            {"name": "Barnatore Demo – Qendër", "short": "Prishtinë",
             "address": "Qendra, Prishtinë", "plan": (100, 20)},
            {"name": "Barnatore Demo – Prizren", "short": "Prizren",
             "address": "Shadërvan, Prizren", "plan": (30, 5)},
        ],
    },
]


# ---------------------------------------------------------------------------
# Ndihmëse
# ---------------------------------------------------------------------------

@contextmanager
def db():
    """Hap një lidhje me SQLite dhe e mbyll automatikisht."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def _ts(dt):
    return dt.strftime(TIME_FMT)


def _parse(value):
    return datetime.strptime(value, TIME_FMT) if value else None


def fmt_duration(minutes):
    """120 -> '2 orë', 75 -> '1 orë 15 min', 0.4 -> '< 1 min'."""
    minutes = int(round(minutes))
    if minutes < 1:
        return "< 1 min"
    hours, mins = divmod(minutes, 60)
    if hours and mins:
        return f"{hours} orë {mins} min"
    if hours:
        return f"{hours} orë"
    return f"{mins} min"


def time_ago(dt, now):
    """Kthen tekst si 'tani', 'para 40 sek', 'para 5 min'."""
    seconds = int((now - dt).total_seconds())
    if seconds < 10:
        return "tani"
    if seconds < 60:
        return f"para {seconds} sek"
    if seconds < 3600:
        return f"para {seconds // 60} min"
    if seconds < 86400:
        return f"para {seconds // 3600} orësh"
    return f"para {seconds // 86400} ditësh"


# ---------------------------------------------------------------------------
# Tekstet e lajmërimeve (si duken në Viber)
# ---------------------------------------------------------------------------

def build_alert(cause, device, location_name, when):
    """Ndërton titullin, mesazhin Viber dhe ashpërsinë për një ngjarje."""
    hhmm = when.strftime("%H:%M")
    if cause == "rryme":
        return {
            "device": "Të gjitha pajisjet", "severity": "critical", "title": "Ra rryma",
            "channel": "Viber + SMS",
            "message": (f"NetGuard: Ka rënë rryma në {location_name} ({hhmm}). "
                        "Të gjitha pajisjet u fikën njëkohësisht. NetGuard Box e raportoi "
                        "ndërprerjen përmes 4G, duke punuar me bateri rezervë."),
        }
    if cause == "isp":
        return {
            "device": "Interneti", "severity": "critical", "title": "Ra interneti (ISP)",
            "channel": "Viber + SMS",
            "message": (f"NetGuard: Ra interneti nga ISP-ja në {location_name} ({hhmm}). "
                        "Routeri juaj punon në rregull."),
        }
    # Problem me një pajisje të vetme
    if device == "Arka fiskale":
        return {
            "device": device, "severity": "critical", "title": "Arka fiskale nuk komunikon",
            "channel": "Viber + SMS",
            "message": (f"NetGuard: Arka fiskale nuk komunikon në {location_name} ({hhmm}). "
                        "Interneti punon në rregull – rindizni arkën ose kontrolloni kabllon e rrjetit."),
        }
    if device == "POS":
        return {
            "device": device, "severity": "critical", "title": "POS nuk përgjigjet",
            "channel": "Viber + SMS",
            "message": (f"NetGuard: POS-i nuk përgjigjet në {location_name} ({hhmm}). "
                        "Interneti punon – problemi është te pajisja POS."),
        }
    return {
        "device": device, "severity": "warning", "title": f"{device} offline",
        "channel": "Viber",
        "message": (f"NetGuard: {device} është offline në {location_name} ({hhmm}). "
                    "Interneti punon – kontrolloni kabllon ose rrymën e pajisjes."),
    }


def recovery_message(alert):
    """Mesazhi që dërgohet kur problemi zgjidhet."""
    subject = {"rryme": "Rryma", "isp": "Interneti"}.get(alert["cause"], alert["device"])
    return (f"NetGuard: {subject} u rikthye në {alert['location']} ({alert['end_hhmm']}). "
            f"Ndërprerja zgjati {alert['duration']}.")


# ---------------------------------------------------------------------------
# Krijimi i databazës dhe të dhënave demo
# ---------------------------------------------------------------------------

SCHEMA = """
DROP TABLE IF EXISTS alerts;
DROP TABLE IF EXISTS devices;
DROP TABLE IF EXISTS locations;
DROP TABLE IF EXISTS businesses;

CREATE TABLE businesses (
    id INTEGER PRIMARY KEY, name TEXT, city TEXT, kind TEXT, package TEXT
);
CREATE TABLE locations (
    id INTEGER PRIMARY KEY, business_id INTEGER, name TEXT, short_name TEXT,
    address TEXT, isp TEXT, plan_down REAL, plan_up REAL,
    internet_online INTEGER, power_on INTEGER,
    speed_down REAL, speed_up REAL, ping REAL
);
CREATE TABLE devices (
    id INTEGER PRIMARY KEY, location_id INTEGER, name TEXT, kind TEXT, ip TEXT,
    critical INTEGER, status TEXT, note TEXT, last_seen TEXT, latency REAL
);
CREATE TABLE alerts (
    id INTEGER PRIMARY KEY, location_id INTEGER, device TEXT, cause TEXT,
    severity TEXT, title TEXT, message TEXT, channel TEXT,
    started_at TEXT, ended_at TEXT
);
"""


def init_db():
    """Krijon (ose rikrijon) databazën me të dhëna të freskëta demo.

    Thirret sa herë niset aplikacioni, që historiku të jetë gjithmonë
    "30 ditët e fundit" në lidhje me sot.
    """
    rng = random.Random(SEED)
    now = datetime.now().replace(microsecond=0)
    with db() as conn:
        conn.executescript(SCHEMA)
        for biz in BUSINESSES:
            cur = conn.execute(
                "INSERT INTO businesses (name, city, kind, package) VALUES (?, ?, ?, ?)",
                (biz["name"], biz["city"], biz["kind"], biz["package"]))
            biz_id = cur.lastrowid
            for loc in biz["locations"]:
                down, up = loc["plan"]
                cur = conn.execute(
                    """INSERT INTO locations (business_id, name, short_name, address, isp,
                       plan_down, plan_up, internet_online, power_on, speed_down, speed_up, ping)
                       VALUES (?, ?, ?, ?, ?, ?, ?, 1, 1, ?, ?, ?)""",
                    (biz_id, loc["name"], loc["short"], loc["address"], "ISP Demo (fibër)",
                     down, up, down * 0.93, up * 0.95, 14))
                loc_id = cur.lastrowid
                for name, kind, ip, critical in DEVICE_TEMPLATE:
                    conn.execute(
                        """INSERT INTO devices (location_id, name, kind, ip, critical, status,
                           note, last_seen, latency) VALUES (?, ?, ?, ?, ?, 'online', '', ?, ?)""",
                        (loc_id, name, kind, ip, int(critical), _ts(now), rng.uniform(1, 9)))
                _seed_history(conn, loc_id, loc["name"], rng, now)


def _seed_history(conn, loc_id, loc_name, rng, now):
    """Gjeneron ndërprerje të rastësishme (por realiste) për 30 ditët e fundit."""
    first_day = now.date() - timedelta(days=HISTORY_DAYS - 1)
    for offset in range(HISTORY_DAYS):
        day = first_day + timedelta(days=offset)
        events = []
        if rng.random() < 0.13:
            events.append(("rryme", None, rng.randint(8, 95)))
        if rng.random() < 0.22:
            events.append(("isp", None, rng.randint(4, 70)))
        if rng.random() < 0.20:
            events.append(("pajisje", rng.choice(FAULTY_DEVICES), rng.randint(3, 45)))

        for cause, device, minutes in events:
            start = datetime.combine(day, time(rng.randint(7, 21), rng.randint(0, 59)))
            end = start + timedelta(minutes=minutes)
            if end >= now:          # mos krijo ngjarje "në të ardhmen"
                continue
            info = build_alert(cause, device, loc_name, start)
            conn.execute(
                """INSERT INTO alerts (location_id, device, cause, severity, title, message,
                   channel, started_at, ended_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (loc_id, info["device"], cause, info["severity"], info["title"],
                 info["message"], info["channel"], _ts(start), _ts(end)))


# ---------------------------------------------------------------------------
# "Matja" e gjendjes – lëvizje të vogla që paneli të duket i gjallë
# ---------------------------------------------------------------------------

def _tick(conn, loc, now):
    """Përditëson shpejtësinë, ping-un dhe 'parë së fundi' për pajisjet që punojnë."""
    if loc["internet_online"]:
        down = loc["plan_down"] * random.uniform(0.86, 0.98)
        up = loc["plan_up"] * random.uniform(0.86, 0.98)
        ping = random.uniform(9, 24)
    else:
        down, up, ping = 0, 0, None
    conn.execute("UPDATE locations SET speed_down=?, speed_up=?, ping=? WHERE id=?",
                 (down, up, ping, loc["id"]))

    devices = conn.execute(
        "SELECT id, kind FROM devices WHERE location_id=? AND status != 'offline'",
        (loc["id"],)).fetchall()
    for dev in devices:
        seen = now - timedelta(seconds=random.randint(0, 8))
        latency = random.uniform(3, 18) if dev["kind"] == "camera" else random.uniform(1, 9)
        conn.execute("UPDATE devices SET last_seen=?, latency=? WHERE id=?",
                     (_ts(seen), latency, dev["id"]))


# ---------------------------------------------------------------------------
# Leximi i të dhënave
# ---------------------------------------------------------------------------

def _alert_dict(row, now):
    start = _parse(row["started_at"])
    end = _parse(row["ended_at"])
    minutes = ((end or now) - start).total_seconds() / 60
    alert = {
        "id": row["id"],
        "location_id": row["location_id"],
        "location": row["location"],
        "device": row["device"],
        "cause": row["cause"],
        "cause_label": CAUSES[row["cause"]]["label"],
        "cause_icon": CAUSES[row["cause"]]["icon"],
        "severity": row["severity"],
        "title": row["title"],
        "message": row["message"],
        "channel": row["channel"],
        "started_at": row["started_at"],
        "start_hhmm": start.strftime("%H:%M"),
        "start_full": start.strftime("%d.%m.%Y %H:%M"),
        "date": start.strftime("%d.%m.%Y"),
        "end_hhmm": end.strftime("%H:%M") if end else None,
        "active": end is None,
        "duration_min": round(minutes, 1),
        "duration": fmt_duration(minutes),
    }
    alert["recovery_message"] = recovery_message(alert) if end else None
    return alert


def _fetch_alerts(conn, now, location_id=None, since=None, limit=None):
    sql = """SELECT a.*, l.name AS location FROM alerts a
             JOIN locations l ON l.id = a.location_id WHERE 1=1"""
    params = []
    if location_id:
        sql += " AND a.location_id = ?"
        params.append(location_id)
    if since:
        sql += " AND a.started_at >= ?"
        params.append(_ts(since))
    sql += " ORDER BY a.started_at DESC, a.id DESC"
    if limit:
        sql += f" LIMIT {int(limit)}"
    return [_alert_dict(r, now) for r in conn.execute(sql, params).fetchall()]


def _downtime(alerts, since, now, causes=("rryme", "isp")):
    """Minutat pa internet (rrymë + ISP) brenda periudhës."""
    total = 0.0
    for a in alerts:
        if a["cause"] not in causes:
            continue
        start = max(_parse(a["started_at"]), since)
        end = _parse(a["started_at"]) + timedelta(minutes=a["duration_min"])
        end = min(end, now)
        if end > start:
            total += (end - start).total_seconds() / 60
    return total


def _uptime(alerts, now):
    since = now - timedelta(days=HISTORY_DAYS)
    window = HISTORY_DAYS * 24 * 60
    return round(max(0.0, 100 * (1 - _downtime(alerts, since, now) / window)), 2)


def _speed_history(loc, alerts, now, points=30, step_min=2):
    """Shpejtësia e internetit (Mbps) për 60 minutat e fundit – për grafikun e panelit.

    Vlerat janë të qëndrueshme për çdo interval 2-minutësh (seed nga koha), që grafiku
    të mos "kërcejë" në çdo rifreskim. Gjatë ndërprerjeve (rrymë/ISP) vlera është 0.
    """
    outages = []
    for a in alerts:
        if a["cause"] in ("rryme", "isp"):
            start = _parse(a["started_at"])
            outages.append((start, start + timedelta(minutes=a["duration_min"])))

    grid_end = now.replace(second=0) - timedelta(minutes=now.minute % step_min)
    labels, values = [], []
    for i in range(points - 1, 0, -1):
        t = grid_end - timedelta(minutes=i * step_min)
        down = any(s <= t <= e for s, e in outages)
        rng = random.Random(f"{loc['id']}-{t:%Y%m%d%H%M}")
        labels.append(t.strftime("%H:%M"))
        values.append(0 if down else round(loc["plan_down"] * rng.uniform(0.84, 0.98), 1))
    # Pika e fundit = matja aktuale
    labels.append(now.strftime("%H:%M"))
    values.append(round(loc["speed_down"], 1))
    return {"labels": labels, "values": values}


def _diagnosis(loc, devices):
    """Logjika që i tregon pronarit shkakun e mundshëm të problemit."""
    if not loc["power_on"]:
        return {"level": "critical", "icon": "zap", "title": "Ka rënë rryma",
                "text": ("Të gjitha pajisjet u fikën në të njëjtin moment dhe pajisja NetGuard "
                         "kaloi në bateri rezervë. Shkaku i mundshëm: ndërprerje e furnizimit me "
                         "rrymë – jo problem i internetit apo i pajisjeve tuaja.")}
    if not loc["internet_online"]:
        return {"level": "critical", "icon": "globe", "title": "Problem te ofruesi i internetit (ISP)",
                "text": ("Routeri juaj punon dhe rrjeti lokal është në rregull, por nuk ka lidhje "
                         "me internetin. Shkaku i mundshëm: ndërprerje nga ISP-ja. Ndërprerja po "
                         "regjistrohet automatikisht për raportin që mund t'ia dërgoni ISP-së.")}
    broken = [d for d in devices if d["status"] == "offline"]
    if broken:
        names = ", ".join(d["name"] for d in broken)
        level = "critical" if any(d["critical"] for d in broken) else "warning"
        return {"level": level, "icon": "wrench", "title": f"Problem me pajisjen: {names}",
                "text": ("Interneti dhe routeri punojnë normalisht. Problemi është te pajisja "
                         "juaj – kontrolloni kabllon e rrjetit, rrymën e pajisjes ose rindizeni.")}
    return {"level": "ok", "icon": "check-circle", "title": "Gjithçka punon normalisht",
            "text": "Interneti dhe të gjitha pajisjet e monitoruara janë online."}


def _location_row(conn, location_id):
    row = conn.execute(
        """SELECT l.*, b.name AS business, b.package, b.kind FROM locations l
           JOIN businesses b ON b.id = l.business_id WHERE l.id = ?""",
        (location_id,)).fetchone()
    if row is None:
        raise KeyError(location_id)
    return row


def location_status(location_id, conn=None):
    """Gjendja e plotë e një lokacioni – përdoret nga paneli (Paneli)."""
    if conn is None:
        with db() as c:
            return location_status(location_id, c)

    now = datetime.now().replace(microsecond=0)
    _tick(conn, _location_row(conn, location_id), now)
    loc = _location_row(conn, location_id)

    devices = []
    for d in conn.execute("SELECT * FROM devices WHERE location_id=? ORDER BY id", (location_id,)):
        online = d["status"] != "offline"
        devices.append({
            "id": d["id"], "name": d["name"], "kind": d["kind"], "ip": d["ip"],
            "icon": DEVICE_ICONS[d["kind"]], "critical": bool(d["critical"]),
            "status": d["status"], "status_label": STATUS_LABELS[d["status"]],
            "note": d["note"] or "",
            "latency": round(d["latency"]) if online else None,
            "last_seen": time_ago(_parse(d["last_seen"]), now),
        })

    month_alerts = _fetch_alerts(conn, now, location_id, since=now - timedelta(days=HISTORY_DAYS))
    open_alerts = [a for a in month_alerts if a["active"]]
    counts = {s: sum(1 for d in devices if d["status"] == s) for s in STATUS_LABELS}
    diagnosis = _diagnosis(loc, devices)
    latest = conn.execute("SELECT MAX(id) FROM alerts").fetchone()[0] or 0

    return {
        "location": {
            "id": loc["id"], "name": loc["name"], "short_name": loc["short_name"],
            "business": loc["business"], "package": loc["package"], "kind": loc["kind"],
            "address": loc["address"], "isp": loc["isp"],
        },
        "internet": {
            "online": bool(loc["internet_online"]), "power_on": bool(loc["power_on"]),
            "speed_down": round(loc["speed_down"], 1), "speed_up": round(loc["speed_up"], 1),
            "plan_down": loc["plan_down"], "plan_up": loc["plan_up"],
            "ping": round(loc["ping"]) if loc["ping"] else None,
        },
        "uptime": _uptime(month_alerts, now),
        "speed_history": _speed_history(loc, month_alerts, now),
        "overall": diagnosis["level"],
        "diagnosis": diagnosis,
        "devices": devices,
        "counts": counts,
        "open_alerts": open_alerts,
        "recent_alerts": month_alerts[:6],
        "latest_alert_id": latest,
        "server_time": now.strftime("%H:%M:%S"),
    }


def list_locations(business_id=None):
    with db() as conn:
        sql = """SELECT l.id, l.name, l.short_name, b.id AS business_id, b.name AS business,
                 b.package FROM locations l JOIN businesses b ON b.id = l.business_id"""
        params = ()
        if business_id:
            sql += " WHERE b.id = ?"
            params = (business_id,)
        return [dict(r) for r in conn.execute(sql + " ORDER BY l.id", params)]


def get_business(business_id):
    with db() as conn:
        row = conn.execute("SELECT * FROM businesses WHERE id=?", (business_id,)).fetchone()
        return dict(row) if row else None


def business_overview(business_id):
    """Gjendja e të gjitha lokacioneve të një biznesi (pamja me shumë lokacione)."""
    with db() as conn:
        ids = [r["id"] for r in conn.execute(
            "SELECT id FROM locations WHERE business_id=? ORDER BY id", (business_id,))]
        return [location_status(i, conn) for i in ids]


def active_alert_count(location_id):
    """Numri i lajmërimeve aktive (për etiketën në menynë anësore)."""
    with db() as conn:
        return conn.execute(
            "SELECT COUNT(*) FROM alerts WHERE location_id=? AND ended_at IS NULL",
            (location_id,)).fetchone()[0]


def list_alerts(location_id=None, limit=200):
    now = datetime.now().replace(microsecond=0)
    with db() as conn:
        return _fetch_alerts(conn, now, location_id, limit=limit)


def viber_feed(alerts, limit=7):
    """Kthen mesazhet si do të dukeshin në bisedën Viber (nga më e vjetra te më e reja)."""
    messages = []
    for a in alerts:
        start = _parse(a["started_at"])
        messages.append({"when": start, "kind": a["severity"], "text": a["message"],
                         "time": a["start_hhmm"], "date": a["date"]})
        if a["recovery_message"]:
            end = start + timedelta(minutes=a["duration_min"])
            messages.append({"when": end, "kind": "ok", "text": a["recovery_message"],
                             "time": a["end_hhmm"], "date": end.strftime("%d.%m.%Y")})
    messages.sort(key=lambda m: m["when"])
    # Etiketat e ditës si në Viber: "Sot", "Dje" ose data
    today = datetime.now().date()
    for m in messages:
        delta = (today - m["when"].date()).days
        m["date"] = {0: "Sot", 1: "Dje"}.get(delta, m["date"])
    return messages[-limit:]


# ---------------------------------------------------------------------------
# Raporti mujor
# ---------------------------------------------------------------------------

def monthly_report(location_id):
    now = datetime.now().replace(microsecond=0)
    first_day = now.date() - timedelta(days=HISTORY_DAYS - 1)
    since = datetime.combine(first_day, time.min)

    with db() as conn:
        loc = _location_row(conn, location_id)
        alerts = _fetch_alerts(conn, now, location_id, since=since)

    days = [first_day + timedelta(days=i) for i in range(HISTORY_DAYS)]
    series = {cause: [0] * HISTORY_DAYS for cause in CAUSES}
    downtime_by_cause = {cause: 0.0 for cause in CAUSES}
    counts = {cause: 0 for cause in CAUSES}
    for a in alerts:
        idx = (_parse(a["started_at"]).date() - first_day).days
        series[a["cause"]][idx] += 1
        counts[a["cause"]] += 1
        downtime_by_cause[a["cause"]] += a["duration_min"]

    internet_down = downtime_by_cause["rryme"] + downtime_by_cause["isp"]
    longest = max(alerts, key=lambda a: a["duration_min"]) if alerts else None
    isp_alerts = sorted([a for a in alerts if a["cause"] == "isp"], key=lambda a: a["started_at"])

    return {
        "location": {"id": loc["id"], "name": loc["name"], "business": loc["business"],
                     "address": loc["address"], "isp": loc["isp"], "package": loc["package"],
                     "plan_down": loc["plan_down"], "plan_up": loc["plan_up"]},
        "period": f"{first_day.strftime('%d.%m.%Y')} – {now.strftime('%d.%m.%Y')}",
        "generated_at": now.strftime("%d.%m.%Y %H:%M"),
        "labels": [d.strftime("%d.%m") for d in days],
        "series": series,
        "causes": CAUSES,
        "counts": counts,
        "total_outages": len(alerts),
        "downtime_min": {c: round(v) for c, v in downtime_by_cause.items()},
        "downtime_fmt": {c: fmt_duration(v) for c, v in downtime_by_cause.items()},
        "internet_downtime": fmt_duration(internet_down),
        "device_downtime": fmt_duration(downtime_by_cause["pajisje"]),
        "uptime": _uptime(alerts, now),
        "longest": longest,
        "isp_alerts": isp_alerts,
        "isp_downtime": fmt_duration(downtime_by_cause["isp"]),
    }


# ---------------------------------------------------------------------------
# Skenarët "Simulo problem"
# ---------------------------------------------------------------------------

SCENARIOS = ("power", "isp", "fiscal", "camera", "restore")


def _open_alert(conn, loc, cause, device, now):
    """Krijon një lajmërim aktiv (nëse i njëjti nuk është tashmë aktiv)."""
    info = build_alert(cause, device, loc["name"], now)
    exists = conn.execute(
        "SELECT id FROM alerts WHERE location_id=? AND cause=? AND device=? AND ended_at IS NULL",
        (loc["id"], cause, info["device"])).fetchone()
    if exists:
        return None
    conn.execute(
        """INSERT INTO alerts (location_id, device, cause, severity, title, message, channel,
           started_at, ended_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL)""",
        (loc["id"], info["device"], cause, info["severity"], info["title"],
         info["message"], info["channel"], _ts(now)))
    return info


def _set_device(conn, loc_id, name, status, note, now):
    conn.execute(
        "UPDATE devices SET status=?, note=?, last_seen=? WHERE location_id=? AND name=?",
        (status, note, _ts(now), loc_id, name))


def simulate(location_id, scenario):
    """Aplikon një skenar problemi dhe kthen njoftimin që shfaqet në ekran."""
    if scenario not in SCENARIOS:
        raise ValueError(scenario)
    now = datetime.now().replace(microsecond=0)

    with db() as conn:
        loc = _location_row(conn, location_id)
        lid = loc["id"]

        if scenario == "restore":
            open_rows = conn.execute(
                "SELECT started_at FROM alerts WHERE location_id=? AND ended_at IS NULL",
                (lid,)).fetchall()
            conn.execute("UPDATE alerts SET ended_at=? WHERE location_id=? AND ended_at IS NULL",
                         (_ts(now), lid))
            conn.execute("UPDATE devices SET status='online', note='', last_seen=? WHERE location_id=?",
                         (_ts(now), lid))
            conn.execute("UPDATE locations SET internet_online=1, power_on=1 WHERE id=?", (lid,))
            if not open_rows:
                return {"severity": "ok", "title": "Asnjë problem aktiv",
                        "message": f"NetGuard: Gjithçka punon normalisht në {loc['name']}."}
            longest = max((now - _parse(r["started_at"])).total_seconds() / 60 for r in open_rows)
            return {"severity": "ok", "title": "Gjendja u normalizua",
                    "message": (f"NetGuard: Gjendja u normalizua në {loc['name']} "
                                f"({now.strftime('%H:%M')}). Ndërprerja zgjati {fmt_duration(longest)}.")}

        if scenario == "power":
            conn.execute("UPDATE locations SET power_on=0, internet_online=0 WHERE id=?", (lid,))
            conn.execute("UPDATE devices SET status='offline', note='Pa rrymë', last_seen=? "
                         "WHERE location_id=? AND status != 'offline'", (_ts(now), lid))
            info = _open_alert(conn, loc, "rryme", None, now)

        elif scenario == "isp":
            conn.execute("UPDATE locations SET internet_online=0 WHERE id=?", (lid,))
            _set_device(conn, lid, "Router", "online", "Punon – pa sinjal nga ISP-ja", now)
            _set_device(conn, lid, "Arka fiskale", "warning", "Pa lidhje me serverin fiskal", now)
            _set_device(conn, lid, "POS", "warning", "Pa lidhje me bankën", now)
            info = _open_alert(conn, loc, "isp", None, now)

        elif scenario == "fiscal":
            _set_device(conn, lid, "Arka fiskale", "offline", "Nuk përgjigjet në rrjet", now)
            info = _open_alert(conn, loc, "pajisje", "Arka fiskale", now)

        else:  # camera
            _set_device(conn, lid, "Kamera 2", "offline", "Nuk përgjigjet në rrjet", now)
            info = _open_alert(conn, loc, "pajisje", "Kamera 2", now)

    if info is None:
        return {"severity": "info", "title": "Ky problem është tashmë aktiv",
                "message": "Përdorni “Rikthe gjendjen normale” për ta zgjidhur."}
    return {"severity": info["severity"], "title": info["title"], "message": info["message"]}
