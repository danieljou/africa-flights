# -*- coding: utf-8 -*-
import sys, io

sys.stdout = io.TextIOWrapper(
    sys.stdout.buffer, encoding="utf-8", errors="replace"
)
sys.stderr = io.TextIOWrapper(
    sys.stderr.buffer, encoding="utf-8", errors="replace"
)

import json, os, sqlite3, threading, time, queue, logging
from datetime import datetime, timedelta
from functools import wraps
from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    Response,
    stream_with_context,
    session,
    redirect,
    url_for,
)
from werkzeug.security import generate_password_hash, check_password_hash

sys.path.insert(0, ".")
from data.airports import AFRICAN_AIRPORTS, search_airports
from data.airlines import AIRLINES, get_active_airlines
from scraper import SearchParams, run_scrape_sync

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "africa_flights_xK9mN3pQ_2025")
_data_dir = os.environ.get("DATA_DIR", ".")
DB_PATH = os.path.join(_data_dir, "aggregator.db")
CONFIG_PATH = os.path.join(_data_dir, "config.json")
log_queue = queue.Queue(maxsize=1000)


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)

    return decorated


# ── LOGGING ──────────────────────────────────────────────────────
class QueueHandler(logging.Handler):
    def emit(self, record):
        try:
            log_queue.put_nowait(
                {
                    "msg": self.format(record),
                    "level": record.levelname,
                    "ts": datetime.now().strftime("%H:%M:%S"),
                }
            )
        except queue.Full:
            pass


logger = logging.getLogger("aggregator")
logger.setLevel(logging.INFO)
qh = QueueHandler()
qh.setFormatter(logging.Formatter("%(message)s"))
logger.addHandler(qh)
ch = logging.StreamHandler(sys.stdout)
ch.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
logger.addHandler(ch)


# ── BASE DE DONNEES ───────────────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            origin TEXT, destination TEXT,
            departure_date TEXT, return_date TEXT,
            airline TEXT, airline_code TEXT,
            price_usd REAL, price_per_pax REAL,
            departure_time TEXT, arrival_time TEXT,
            duration TEXT, stops INTEGER,
            flight_number TEXT, via TEXT,
            cabin_class TEXT, passengers INTEGER,
            currency TEXT DEFAULT 'USD',
            scraped_at TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS searches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            origin TEXT, destination TEXT,
            departure_date TEXT, airlines TEXT,
            params TEXT, launched_at TEXT,
            results_count INTEGER DEFAULT 0
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            origin TEXT, destination TEXT,
            departure_date TEXT,
            airline_code TEXT,
            price_usd REAL, alert_type TEXT,
            sent_at TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS watches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            origin TEXT, destination TEXT,
            departure_date TEXT, airlines TEXT,
            cabin_class TEXT, max_stops INTEGER,
            adults INTEGER, price_threshold REAL,
            drop_pct REAL, active INTEGER DEFAULT 1,
            created_at TEXT
        )
    """)
    conn.commit()
    conn.close()


def init_user():
    conn = sqlite3.connect(DB_PATH)
    existing = conn.execute(
        "SELECT id FROM users WHERE username = ?", ("lionel",)
    ).fetchone()
    if not existing:
        conn.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            ("lionel", generate_password_hash("Lionel@2025!")),
        )
        conn.commit()
    conn.close()


def save_results(results: list, search_params: dict):
    conn = sqlite3.connect(DB_PATH)
    for r in results:
        conn.execute(
            """
            INSERT INTO results
            (origin, destination, departure_date, return_date,
             airline, airline_code, price_usd, price_per_pax,
             departure_time, arrival_time, duration, stops,
             flight_number, via, cabin_class, passengers, currency, scraped_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
            (
                r.get("origin"),
                r.get("destination"),
                r.get("departure_date"),
                r.get("return_date"),
                r.get("airline"),
                r.get("airline_code"),
                r.get("price_usd"),
                r.get("price_per_pax"),
                r.get("departure_time"),
                r.get("arrival_time"),
                r.get("duration"),
                r.get("stops"),
                r.get("flight_number"),
                r.get("via"),
                r.get("cabin_class"),
                r.get("passengers"),
                r.get("currency", "USD"),
                r.get("scraped_at"),
            ),
        )
    conn.execute(
        """
        INSERT INTO searches (origin, destination, departure_date, airlines, params, launched_at, results_count)
        VALUES (?,?,?,?,?,?,?)
    """,
        (
            search_params.get("origin"),
            search_params.get("destination"),
            search_params.get("departure_date"),
            json.dumps(search_params.get("airlines", [])),
            json.dumps(search_params),
            datetime.utcnow().isoformat(),
            len(results),
        ),
    )
    conn.commit()
    conn.close()


def get_recent_results(limit=200):
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        """
        SELECT origin, destination, departure_date, airline, airline_code,
               price_usd, price_per_pax, departure_time, arrival_time,
               duration, stops, flight_number, via, cabin_class, passengers, scraped_at
        FROM results ORDER BY scraped_at DESC LIMIT ?
    """,
        (limit,),
    ).fetchall()
    conn.close()
    keys = [
        "origin",
        "destination",
        "departure_date",
        "airline",
        "airline_code",
        "price_usd",
        "price_per_pax",
        "departure_time",
        "arrival_time",
        "duration",
        "stops",
        "flight_number",
        "via",
        "cabin_class",
        "passengers",
        "scraped_at",
    ]
    return [dict(zip(keys, r)) for r in rows]


def get_stats():
    conn = sqlite3.connect(DB_PATH)
    total = conn.execute("SELECT COUNT(*) FROM results").fetchone()[0]
    searches = conn.execute("SELECT COUNT(*) FROM searches").fetchone()[0]
    airlines = conn.execute(
        "SELECT COUNT(DISTINCT airline_code) FROM results"
    ).fetchone()[0]
    routes = conn.execute(
        "SELECT COUNT(DISTINCT origin||destination) FROM results"
    ).fetchone()[0]
    best = conn.execute(
        "SELECT MIN(price_usd), airline FROM results WHERE price_usd > 0"
    ).fetchone()
    conn.close()
    return {
        "total_results": total,
        "total_searches": searches,
        "airlines_seen": airlines,
        "routes_tracked": routes,
        "best_price": best[0] if best and best[0] else None,
        "best_airline": best[1] if best and best[1] else "-",
    }


def get_watches():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("""
        SELECT id, origin, destination, departure_date, airlines,
               cabin_class, max_stops, adults, price_threshold, drop_pct, active, created_at
        FROM watches WHERE active=1 ORDER BY created_at DESC
    """).fetchall()
    conn.close()
    keys = [
        "id",
        "origin",
        "destination",
        "departure_date",
        "airlines",
        "cabin_class",
        "max_stops",
        "adults",
        "price_threshold",
        "drop_pct",
        "active",
        "created_at",
    ]
    return [dict(zip(keys, r)) for r in rows]


# ── CONFIG ────────────────────────────────────────────────────────
DEFAULT_CONFIG = {
    "email": {
        "enabled": False,
        "sender": "",
        "password": "",
        "recipient": "",
        "smtp_host": "smtp.gmail.com",
        "smtp_port": 587,
    },
    "telegram_targets": [],  # [{"id":str,"name":str,"enabled":bool,"bot_token":str,"chat_id":str}]
    "default_currency": "USD",
    "scheduler_interval_hours": 6,
}


def load_config():
    try:
        return {
            **DEFAULT_CONFIG,
            **json.load(open(CONFIG_PATH, encoding="utf-8")),
        }
    except Exception:
        return DEFAULT_CONFIG.copy()


def save_config(cfg):
    json.dump(cfg, open(CONFIG_PATH, "w", encoding="utf-8"), indent=2)


# ── HELPERS ───────────────────────────────────────────────────────
def _dates_from(start_date: str, days: int = 90) -> list:
    base = datetime.strptime(start_date, "%Y-%m-%d")
    return [
        (base + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(days)
    ]


def _dates_next_90() -> list:
    return _dates_from(datetime.now().strftime("%Y-%m-%d"), 90)


# ── SCHEDULER ─────────────────────────────────────────────────────
scheduler_state = {"running": False, "next_run": None}


def scheduler_loop():
    cfg = load_config()
    freq = cfg.get("scheduler_interval_hours", 6)
    logger.info(f"[SCHEDULER] Demarre - frequence {freq}h")
    scheduler_state["next_run"] = (
        datetime.now() + timedelta(hours=freq)
    ).strftime("%Y-%m-%d %H:%M")
    while scheduler_state["running"]:
        now = datetime.now()
        next_run = datetime.strptime(
            scheduler_state["next_run"], "%Y-%m-%d %H:%M"
        )
        if now >= next_run:
            logger.info("[SCHEDULER] Lancement automatique des surveillances")
            watches = get_watches()
            for w in watches:
                airlines = json.loads(w["airlines"]) if w["airlines"] else []
                logger.info(
                    f"[SCHEDULER] {w['origin']}->{w['destination']} : scan 90 jours"
                )
                for scan_date in _dates_next_90():
                    if not scheduler_state["running"]:
                        break
                    params = SearchParams(
                        origin=w["origin"],
                        destination=w["destination"],
                        departure_date=scan_date,
                        adults=w["adults"] or 1,
                        cabin_class=w["cabin_class"] or "economy",
                        max_stops=w["max_stops"],
                        airlines=airlines,
                        max_price=w["price_threshold"],
                    )
                    results = run_scrape_sync(params)
                    if results:
                        save_results(results, params.to_dict())
                        _check_alerts(w, results)
                        logger.info(
                            f"[SCHEDULER] {scan_date} : {len(results)} vol(s)"
                        )
                    time.sleep(3)
            freq = load_config().get("scheduler_interval_hours", 6)
            scheduler_state["next_run"] = (
                datetime.now() + timedelta(hours=freq)
            ).strftime("%Y-%m-%d %H:%M")
            logger.info(
                f"[SCHEDULER] Prochain lancement : {scheduler_state['next_run']}"
            )
        time.sleep(30)


def get_alert_previews():
    """Retourne toutes les baisses de prix detectables en BD, non encore alertees."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    previews = []

    routes = conn.execute(
        "SELECT DISTINCT origin, destination, departure_date, airline_code FROM results"
    ).fetchall()

    for route in routes:
        origin, dest, dep_date, airline_code = route

        scans = conn.execute(
            """
            SELECT price_usd, scraped_at, airline, departure_time, arrival_time,
                   duration, stops, flight_number, via, cabin_class, passengers
            FROM results
            WHERE origin=? AND destination=? AND departure_date=? AND airline_code=?
            ORDER BY scraped_at DESC LIMIT 2
            """,
            (origin, dest, dep_date, airline_code),
        ).fetchall()

        if len(scans) < 2:
            continue

        new_p, prev_p = scans[0]["price_usd"], scans[1]["price_usd"]
        if not new_p or not prev_p or new_p >= prev_p:
            continue

        drop_abs = prev_p - new_p
        drop_pct = drop_abs / prev_p * 100

        already = conn.execute(
            """
            SELECT 1 FROM alerts
            WHERE origin=? AND destination=? AND departure_date=?
              AND airline_code=? AND price_usd=?
              AND sent_at > datetime('now', '-24 hours')
            """,
            (origin, dest, dep_date, airline_code, new_p),
        ).fetchone()

        if already:
            continue

        previews.append({
            "origin": origin,
            "destination": dest,
            "departure_date": dep_date,
            "airline_code": airline_code,
            "airline": scans[0]["airline"],
            "new_price": new_p,
            "old_price": prev_p,
            "price_usd": new_p,
            "drop_abs": round(drop_abs, 2),
            "drop_pct": round(drop_pct, 1),
            "departure_time": scans[0]["departure_time"],
            "arrival_time": scans[0]["arrival_time"],
            "duration": scans[0]["duration"],
            "stops": scans[0]["stops"],
            "flight_number": scans[0]["flight_number"],
            "via": scans[0]["via"],
            "cabin_class": scans[0]["cabin_class"],
            "passengers": scans[0]["passengers"],
            "scraped_at": scans[0]["scraped_at"],
            "prev_scraped_at": scans[1]["scraped_at"],
        })

    conn.close()
    previews.sort(key=lambda x: x["drop_pct"], reverse=True)
    return previews


def _check_alerts(watch, results):
    """Pour chaque vol du scan, compare avec le dernier prix connu en BD.
    Envoie une alerte si le prix a baisse, en evitant les doublons sur 24h."""
    if not results:
        return

    conn = sqlite3.connect(DB_PATH)

    for r in results:
        new_price = r.get("price_usd")
        if not new_price or new_price <= 0:
            continue

        # Dernier prix connu pour ce vol (avant le scan actuel)
        prev = conn.execute(
            """
            SELECT price_usd, scraped_at
            FROM results
            WHERE origin = ? AND destination = ? AND departure_date = ?
              AND airline_code = ? AND scraped_at < ?
            ORDER BY scraped_at DESC
            LIMIT 1
        """,
            (
                r.get("origin"),
                r.get("destination"),
                r.get("departure_date"),
                r.get("airline_code"),
                r.get("scraped_at"),
            ),
        ).fetchone()

        if not prev:
            continue  # premiere fois qu'on voit ce vol, pas de comparaison

        old_price = prev[0]
        if not old_price or old_price <= 0 or new_price >= old_price:
            continue  # pas de baisse

        drop_abs = old_price - new_price
        drop_pct = drop_abs / old_price * 100

        min_drop = watch.get("drop_pct") or 0
        if drop_pct < min_drop:
            continue  # baisse trop faible par rapport au seuil du watch

        # Anti-doublon : ne pas renvoyer si alerte deja envoyee dans les 24h pour ce meme prix
        already = conn.execute(
            """
            SELECT id FROM alerts
            WHERE origin = ? AND destination = ? AND departure_date = ?
              AND airline_code = ? AND price_usd = ?
              AND sent_at > datetime('now', '-24 hours')
        """,
            (
                r.get("origin"),
                r.get("destination"),
                r.get("departure_date"),
                r.get("airline_code"),
                new_price,
            ),
        ).fetchone()

        if already:
            continue

        flight = {
            **r,
            "old_price": old_price,
            "new_price": new_price,
            "drop_abs": drop_abs,
            "drop_pct": drop_pct,
            "prev_scraped_at": prev[1],
        }

        logger.warning(
            f"[BAISSE] {r.get('origin')}->{r.get('destination')} "
            f"{r.get('airline_code')} : {old_price:.0f}$ -> {new_price:.0f}$ "
            f"(-{drop_pct:.1f}%)"
        )

        _send_alert(flight)

        conn.execute(
            """
            INSERT INTO alerts
            (origin, destination, departure_date, airline_code, price_usd, alert_type, sent_at)
            VALUES (?, ?, ?, ?, ?, 'price_drop', ?)
        """,
            (
                r.get("origin"),
                r.get("destination"),
                r.get("departure_date"),
                r.get("airline_code"),
                new_price,
                datetime.utcnow().isoformat(),
            ),
        )
        conn.commit()

    conn.close()


def _send_alert(flight):
    """Envoie l'alerte Telegram + Email avec toutes les metadonnees du vol."""
    cfg = load_config()

    origin = flight.get("origin", "?")
    dest = flight.get("destination", "?")
    date = flight.get("departure_date", "?")
    airline = flight.get("airline", "?")
    airline_code = flight.get("airline_code", "")
    flight_num = flight.get("flight_number") or ""
    dep_time = flight.get("departure_time") or "--:--"
    arr_time = flight.get("arrival_time") or "--:--"
    duration = flight.get("duration") or "?"
    stops = flight.get("stops")
    via = flight.get("via") or ""
    cabin = flight.get("cabin_class") or "?"
    old_price = flight.get("old_price", 0)
    new_price = flight.get("new_price", 0)
    drop_abs = flight.get("drop_abs", 0)
    drop_pct = flight.get("drop_pct", 0)
    prev_scan = (flight.get("prev_scraped_at") or "")[:16].replace("T", " ")

    stops_label = (
        "Direct"
        if stops == 0
        else f"{stops} escale(s)" if stops is not None else "?"
    )
    via_label = f" via {via}" if via else ""
    fn_label = f" ({flight_num})" if flight_num else ""
    xaf_old = round(old_price * 600)
    xaf_new = round(new_price * 600)

    # ── TELEGRAM ──
    tg_targets = cfg.get("telegram_targets", [])
    if not tg_targets:
        # backward compat : ancienne config single telegram
        old = cfg.get("telegram", {})
        if old.get("enabled") and old.get("bot_token"):
            tg_targets = [{"enabled": True, "bot_token": old["bot_token"],
                           "chat_id": old["chat_id"], "name": "Telegram"}]
    if tg_targets:
        text = (
            f"✈️ <b>BAISSE DE PRIX DETECTEE</b>\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"🛫 <b>{origin} → {dest}</b>\n"
            f"📅 Date vol : {date}\n"
            f"✈️ Compagnie : {airline}{fn_label}\n"
            f"⏰ Horaires : {dep_time} → {arr_time}  ({duration})\n"
            f"🛑 Escales : {stops_label}{via_label}\n"
            f"💺 Classe : {cabin}\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"💸 Ancien prix : <s>{old_price:.0f} $</s>  ({xaf_old:,} F CFA)\n"
            f"🟢 Nouveau prix : <b>{new_price:.0f} $</b>  ({xaf_new:,} F CFA)\n"
            f"📉 Baisse : -{drop_abs:.0f} $  (-{drop_pct:.1f} %)\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"🕐 Scan precedent : {prev_scan}"
        )
        import requests as req
        for t in tg_targets:
            if not t.get("enabled") or not t.get("bot_token"):
                continue
            try:
                req.post(
                    f"https://api.telegram.org/bot{t['bot_token']}/sendMessage",
                    json={"chat_id": t["chat_id"], "text": text, "parse_mode": "HTML"},
                    timeout=10,
                )
                logger.info(
                    f"[TELEGRAM] Alerte -> {t.get('name', t['chat_id'])} : {origin}->{dest} {new_price:.0f}$"
                )
            except Exception as e:
                logger.error(f"[TELEGRAM] Erreur {t.get('name', '')}: {e}")

    # ── EMAIL ──
    ecfg = cfg.get("email", {})
    if ecfg.get("enabled") and ecfg.get("sender"):
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart

        try:
            subject = (
                f"[BAISSE VOL] {origin}→{dest} : "
                f"{old_price:.0f}$ → {new_price:.0f}$ (-{drop_pct:.1f}%)"
            )
            body = f"""
<h2 style="color:#2563eb">✈️ Baisse de prix détectée</h2>
<table border="1" cellpadding="8" cellspacing="0"
       style="border-collapse:collapse;font-family:sans-serif;font-size:14px">
  <tr><td><b>Route</b></td><td>{origin} → {dest}</td></tr>
  <tr><td><b>Date vol</b></td><td>{date}</td></tr>
  <tr><td><b>Compagnie</b></td><td>{airline}{fn_label}</td></tr>
  <tr><td><b>Horaires</b></td><td>{dep_time} → {arr_time} ({duration})</td></tr>
  <tr><td><b>Escales</b></td><td>{stops_label}{via_label}</td></tr>
  <tr><td><b>Classe</b></td><td>{cabin}</td></tr>
  <tr><td><b>Ancien prix</b></td>
      <td><s style="color:#888">{old_price:.0f} $</s> &nbsp;({xaf_old:,} F CFA)</td></tr>
  <tr style="background:#dcfce7">
      <td><b>Nouveau prix</b></td>
      <td><b style="color:#16a34a">{new_price:.0f} $</b> &nbsp;({xaf_new:,} F CFA)</td></tr>
  <tr><td><b>Baisse</b></td>
      <td style="color:#dc2626"><b>-{drop_abs:.0f} $ &nbsp;(-{drop_pct:.1f} %)</b></td></tr>
  <tr><td><b>Scan précédent</b></td><td>{prev_scan}</td></tr>
</table>
"""
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = ecfg["sender"]
            msg["To"] = ecfg["recipient"]
            msg.attach(MIMEText(body, "html", "utf-8"))
            with smtplib.SMTP(ecfg["smtp_host"], ecfg["smtp_port"]) as srv:
                srv.starttls()
                srv.login(ecfg["sender"], ecfg["password"])
                srv.send_message(msg)
            logger.info(f"[EMAIL] Alerte baisse envoyee : {subject}")
        except Exception as e:
            logger.error(f"[EMAIL] Erreur : {e}")


# ── ROUTES FLASK ──────────────────────────────────────────────────
@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        conn = sqlite3.connect(DB_PATH)
        user = conn.execute(
            "SELECT password_hash FROM users WHERE username = ?", (username,)
        ).fetchone()
        conn.close()
        if user and check_password_hash(user[0], password):
            session["logged_in"] = True
            session["username"] = username
            return redirect(url_for("index"))
        error = "Identifiants incorrects"
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def index():
    cfg = load_config()
    stats = get_stats()
    ecfg = cfg.get("email", {})
    flat_cfg = {
        "default_currency": cfg.get("default_currency", "USD"),
        "scheduler_interval_hours": cfg.get("scheduler_interval_hours", 6),
        "email": {
            "enabled": bool(ecfg.get("enabled", False)),
            "sender": str(ecfg.get("sender", "")),
            "password": str(ecfg.get("password", "")),
            "recipient": str(ecfg.get("recipient", "")),
        },
        "telegram_targets": cfg.get("telegram_targets", []),
    }
    return render_template(
        "index.html",
        cfg=flat_cfg,
        stats=stats,
        airports=AFRICAN_AIRPORTS,
        airlines=AIRLINES,
        watches=get_watches(),
        scheduler_running=scheduler_state["running"],
        next_run=scheduler_state.get("next_run", "-"),
    )


@app.route("/api/airports/search")
@login_required
def api_airports_search():
    q = request.args.get("q", "")
    return jsonify(search_airports(q)[:20])


@app.route("/api/search", methods=["POST"])
@login_required
def api_search():
    """Lance une recherche immediate."""
    d = request.json or {}
    try:
        params = SearchParams(
            origin=d["origin"],
            destination=d["destination"],
            departure_date=d["departure_date"],
            return_date=d.get("return_date"),
            adults=d.get("adults", 1),
            children=d.get("children", 0),
            infants=d.get("infants", 0),
            cabin_class=d.get("cabin_class", "economy"),
            max_stops=d.get("max_stops"),
            airlines=d.get("airlines", []),
            max_price=d.get("max_price"),
            currency=d.get("currency", "USD"),
        )
    except KeyError as e:
        return jsonify({"error": f"Champ manquant : {e}"}), 400

    def run_in_thread():
        logger.info(
            f"[SEARCH] Demarrage 90j : {params.origin} -> {params.destination}"
            f" a partir du {params.departure_date}"
        )
        total = 0
        for scan_date in _dates_from(params.departure_date, 90):
            p = SearchParams(
                origin=params.origin,
                destination=params.destination,
                departure_date=scan_date,
                return_date=None,
                adults=getattr(params, "adults", 1),
                children=getattr(params, "children", 0),
                infants=getattr(params, "infants", 0),
                cabin_class=getattr(params, "cabin_class", "economy"),
                max_stops=getattr(params, "max_stops", None),
                airlines=getattr(params, "airlines", []),
                max_price=getattr(params, "max_price", None),
                currency=getattr(params, "currency", "USD"),
            )
            results = run_scrape_sync(p)
            if results:
                save_results(results, p.to_dict())
                total += len(results)
                logger.info(f"[SEARCH] {scan_date} : {len(results)} vol(s)")
            else:
                logger.info(f"[SEARCH] {scan_date} : aucun resultat")
            time.sleep(2)
        logger.info(f"[SEARCH] Termine - {total} vol(s) sur 90 jours")

    t = threading.Thread(target=run_in_thread, daemon=True)
    t.start()
    return jsonify(
        {
            "status": "started",
            "message": (
                f"Recherche lancee : {params.origin} -> {params.destination}"
            ),
        }
    )


@app.route("/api/results")
@login_required
def api_results():
    page     = max(1, int(request.args.get("page", 1)))
    per_page = max(10, min(100, int(request.args.get("per_page", 25))))
    origin      = (request.args.get("origin") or "").upper().strip() or None
    destination = (request.args.get("destination") or "").upper().strip() or None
    airline     = (request.args.get("airline") or "").upper().strip() or None
    cabin       = request.args.get("cabin") or None
    flight_num  = (request.args.get("flight_number") or "").upper().strip() or None
    date_from   = request.args.get("date_from") or None
    date_to     = request.args.get("date_to") or None

    def _int(key):
        try: return int(request.args.get(key))
        except (TypeError, ValueError): return None

    max_stops = _int("stops")
    price_min = _int("price_min")
    price_max = _int("price_max")
    passengers = _int("passengers")

    conds, params = [], []
    if origin:      conds.append("origin = ?");            params.append(origin)
    if destination: conds.append("destination = ?");       params.append(destination)
    if airline:     conds.append("airline_code = ?");      params.append(airline)
    if cabin:       conds.append("cabin_class = ?");       params.append(cabin)
    if flight_num:  conds.append("flight_number LIKE ?");  params.append(f"%{flight_num}%")
    if max_stops is not None: conds.append("stops <= ?");  params.append(max_stops)
    if price_min is not None: conds.append("price_usd >= ?"); params.append(price_min)
    if price_max is not None: conds.append("price_usd <= ?"); params.append(price_max)
    if passengers is not None: conds.append("passengers = ?"); params.append(passengers)
    if date_from:   conds.append("departure_date >= ?");   params.append(date_from)
    if date_to:     conds.append("departure_date <= ?");   params.append(date_to)

    where = ("WHERE " + " AND ".join(conds)) if conds else ""
    conn = sqlite3.connect(DB_PATH)
    total = conn.execute(f"SELECT COUNT(*) FROM results {where}", params).fetchone()[0]
    rows  = conn.execute(
        f"""SELECT origin, destination, departure_date, airline, airline_code,
                   price_usd, price_per_pax, departure_time, arrival_time,
                   duration, stops, flight_number, via, cabin_class, passengers, scraped_at
            FROM results {where}
            ORDER BY scraped_at DESC LIMIT ? OFFSET ?""",
        params + [per_page, (page - 1) * per_page],
    ).fetchall()
    conn.close()
    keys = ["origin","destination","departure_date","airline","airline_code",
            "price_usd","price_per_pax","departure_time","arrival_time",
            "duration","stops","flight_number","via","cabin_class","passengers","scraped_at"]
    return jsonify({
        "results": [dict(zip(keys, r)) for r in rows],
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": max(1, (total + per_page - 1) // per_page),
    })


@app.route("/api/watches", methods=["GET"])
@login_required
def api_get_watches():
    return jsonify(get_watches())


@app.route("/api/watches", methods=["POST"])
@login_required
def api_add_watch():
    d = request.json or {}
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        INSERT INTO watches (origin, destination, departure_date, airlines,
                             cabin_class, max_stops, adults, price_threshold,
                             drop_pct, active, created_at)
        VALUES (?,?,?,?,?,?,?,?,?,1,?)
    """,
        (
            d.get("origin", "").upper(),
            d.get("destination", "").upper(),
            d.get("departure_date", ""),
            json.dumps(d.get("airlines", [])),
            d.get("cabin_class", "economy"),
            d.get("max_stops"),
            d.get("adults", 1),
            d.get("price_threshold"),
            d.get("drop_pct", 5),
            datetime.utcnow().isoformat(),
        ),
    )
    conn.commit()
    conn.close()
    return jsonify({"status": "ok", "message": "Surveillance ajoutee"})


@app.route("/api/watches/<int:watch_id>", methods=["DELETE"])
@login_required
def api_delete_watch(watch_id):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE watches SET active=0 WHERE id=?", (watch_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "ok"})


@app.route("/api/scheduler/start", methods=["POST"])
@login_required
def api_scheduler_start():
    if not scheduler_state["running"]:
        scheduler_state["running"] = True
        threading.Thread(target=scheduler_loop, daemon=True).start()
    return jsonify({"status": "started"})


@app.route("/api/scheduler/stop", methods=["POST"])
@login_required
def api_scheduler_stop():
    scheduler_state["running"] = False
    scheduler_state["next_run"] = None
    return jsonify({"status": "stopped"})


@app.route("/api/scheduler/status")
@login_required
def api_scheduler_status():
    return jsonify(
        {
            "running": scheduler_state["running"],
            "next_run": scheduler_state.get("next_run", "-"),
        }
    )


@app.route("/api/config", methods=["POST"])
@login_required
def api_save_config():
    save_config(request.json or {})
    return jsonify({"status": "ok", "message": "Configuration sauvegardee"})


@app.route("/api/alerts/preview")
@login_required
def api_alerts_preview():
    return jsonify(get_alert_previews())


@app.route("/api/alerts/manual-send", methods=["POST"])
@login_required
def api_alerts_manual_send():
    flight = request.json or {}
    _send_alert(flight)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        INSERT INTO alerts (origin, destination, departure_date, airline_code, price_usd, alert_type, sent_at)
        VALUES (?, ?, ?, ?, ?, 'manual_send', ?)
        """,
        (
            flight.get("origin"), flight.get("destination"), flight.get("departure_date"),
            flight.get("airline_code"), flight.get("new_price"),
            datetime.now().isoformat(),
        ),
    )
    conn.commit()
    conn.close()
    return jsonify({"status": "ok"})


@app.route("/api/alerts/history")
@login_required
def api_alerts_history():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM alerts ORDER BY sent_at DESC LIMIT 100"
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/telegram-targets", methods=["GET"])
@login_required
def api_list_telegram_targets():
    return jsonify(load_config().get("telegram_targets", []))


@app.route("/api/telegram-targets", methods=["POST"])
@login_required
def api_add_telegram_target():
    data = request.json or {}
    cfg = load_config()
    targets = cfg.get("telegram_targets", [])
    target = {
        "id": str(int(time.time() * 1000)),
        "name": data.get("name", "Telegram"),
        "bot_token": data.get("bot_token", ""),
        "chat_id": data.get("chat_id", ""),
        "enabled": True,
    }
    targets.append(target)
    cfg["telegram_targets"] = targets
    save_config(cfg)
    return jsonify({"status": "ok", "target": target})


@app.route("/api/telegram-targets/<tid>", methods=["PUT"])
@login_required
def api_update_telegram_target(tid):
    data = request.json or {}
    cfg = load_config()
    for t in cfg.get("telegram_targets", []):
        if t["id"] == tid:
            for k, v in data.items():
                if k != "id":
                    t[k] = v
            break
    save_config(cfg)
    return jsonify({"status": "ok"})


@app.route("/api/telegram-targets/<tid>", methods=["DELETE"])
@login_required
def api_delete_telegram_target(tid):
    cfg = load_config()
    cfg["telegram_targets"] = [t for t in cfg.get("telegram_targets", []) if t["id"] != tid]
    save_config(cfg)
    return jsonify({"status": "ok"})


@app.route("/api/telegram-targets/<tid>/test", methods=["POST"])
@login_required
def api_test_telegram_target(tid):
    cfg = load_config()
    target = next((t for t in cfg.get("telegram_targets", []) if t["id"] == tid), None)
    if not target:
        return jsonify({"status": "error", "message": "Cible introuvable"}), 404
    if not target.get("bot_token") or not target.get("chat_id"):
        return jsonify({"status": "error", "message": "Token ou Chat ID manquant"}), 400
    try:
        import requests as req
        r = req.post(
            f"https://api.telegram.org/bot{target['bot_token']}/sendMessage",
            json={
                "chat_id": target["chat_id"],
                "text": (
                    f"✅ <b>Test — Africa Flight Aggregator</b>\n"
                    f"━━━━━━━━━━━━━━━━━━\n"
                    f"Config <b>{target.get('name', 'Telegram')}</b> opérationnelle !"
                ),
                "parse_mode": "HTML",
            },
            timeout=10,
        )
        if r.ok:
            return jsonify({"status": "ok", "message": "Message de test envoyé !"})
        return jsonify({"status": "error", "message": r.text}), 400
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/stats")
@login_required
def api_stats():
    return jsonify(get_stats())


@app.route("/api/logs/stream")
@login_required
def api_logs_stream():
    def gen():
        yield 'data: {"msg":"Connecte - en attente de logs...","level":"INFO","ts":"--:--:--"}\n\n'
        while True:
            try:
                entry = log_queue.get(timeout=20)
                yield f"data: {json.dumps(entry)}\n\n"
            except queue.Empty:
                yield 'data: {"msg":"...","level":"PING","ts":""}\n\n'

    return Response(
        stream_with_context(gen()),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


init_db()
init_user()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    logger.info(
        f"[OK] Africa Flight Aggregator demarre sur http://localhost:{port}"
    )
    app.run(debug=False, host="0.0.0.0", port=port, threaded=True)
