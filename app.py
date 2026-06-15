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
    "telegram": {"enabled": False, "bot_token": "", "chat_id": ""},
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
                params = SearchParams(
                    origin=w["origin"],
                    destination=w["destination"],
                    departure_date=w["departure_date"],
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
                time.sleep(10)
            freq = load_config().get("scheduler_interval_hours", 6)
            scheduler_state["next_run"] = (
                datetime.now() + timedelta(hours=freq)
            ).strftime("%Y-%m-%d %H:%M")
            logger.info(
                f"[SCHEDULER] Prochain lancement : {scheduler_state['next_run']}"
            )
        time.sleep(30)


def _check_alerts(watch, results):
    if not results:
        return
    min_price = min(r["price_usd"] for r in results)
    threshold = watch.get("price_threshold")
    if threshold and min_price <= threshold:
        logger.warning(
            f"[ALERTE] {watch['origin']}->{watch['destination']} : {min_price:.0f} USD <= {threshold} USD"
        )
        _send_alert(watch, min_price, "threshold")


def _send_alert(watch, price, alert_type):
    cfg = load_config()
    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart

    ecfg = cfg.get("email", {})
    if ecfg.get("enabled") and ecfg.get("sender"):
        try:
            subject = f"[ALERTE VOL] {watch['origin']}->{watch['destination']} - {price:.0f} USD"
            body = f"<h2>Alerte prix</h2><p>Route : {watch['origin']} -> {watch['destination']}<br>Prix : <b>{price:.0f} USD</b><br>Date : {watch['departure_date']}</p>"
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = ecfg["sender"]
            msg["To"] = ecfg["recipient"]
            msg.attach(MIMEText(body, "html", "utf-8"))
            with smtplib.SMTP(ecfg["smtp_host"], ecfg["smtp_port"]) as srv:
                srv.starttls()
                srv.login(ecfg["sender"], ecfg["password"])
                srv.send_message(msg)
            logger.info(f"[EMAIL] Alerte envoyee : {subject}")
        except Exception as e:
            logger.error(f"[EMAIL] Erreur : {e}")
    tcfg = cfg.get("telegram", {})
    if tcfg.get("enabled") and tcfg.get("bot_token"):
        try:
            import requests as req

            req.post(
                f"https://api.telegram.org/bot{tcfg['bot_token']}/sendMessage",
                json={
                    "chat_id": tcfg["chat_id"],
                    "text": (
                        f"Alerte vol {watch['origin']}->{watch['destination']} : {price:.0f} USD"
                    ),
                    "parse_mode": "HTML",
                },
                timeout=10,
            )
            logger.info("[TELEGRAM] Alerte envoyee")
        except Exception as e:
            logger.error(f"[TELEGRAM] Erreur : {e}")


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
    tcfg = cfg.get("telegram", {})
    flat_cfg = {
        "default_currency": cfg.get("default_currency", "USD"),
        "scheduler_interval_hours": cfg.get("scheduler_interval_hours", 6),
        "email": {
            "enabled": bool(ecfg.get("enabled", False)),
            "sender": str(ecfg.get("sender", "")),
            "password": str(ecfg.get("password", "")),
            "recipient": str(ecfg.get("recipient", "")),
        },
        "telegram": {
            "enabled": bool(tcfg.get("enabled", False)),
            "bot_token": str(tcfg.get("bot_token", "")),
            "chat_id": str(tcfg.get("chat_id", "")),
        },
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
            f"[SEARCH] Demarrage : {params.origin} -> {params.destination}"
        )
        results = run_scrape_sync(params)
        if results:
            save_results(results, params.to_dict())
            logger.info(f"[SEARCH] {len(results)} resultat(s) sauvegardes")
        else:
            logger.warning("[SEARCH] Aucun resultat trouve")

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
    origin = request.args.get("origin")
    destination = request.args.get("destination")
    date = request.args.get("date")
    airline = request.args.get("airline")

    results = get_recent_results(500)
    if origin or destination or date or airline:
        results = [
            r
            for r in results
            if (not origin or r["origin"] == origin.upper())
            and (not destination or r["destination"] == destination.upper())
            and (not date or r["departure_date"] == date)
            and (not airline or r["airline_code"] == airline.upper())
        ]
    return jsonify(results[:200])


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
    logger.info(f"[OK] Africa Flight Aggregator demarre sur http://localhost:{port}")
    app.run(debug=False, host="0.0.0.0", port=port, threaded=True)
