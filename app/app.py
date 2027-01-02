import math
import os
import re
import secrets
import sqlite3
from datetime import date, datetime, timedelta, timezone

from flask import Flask, abort, redirect, render_template_string, request, url_for

app = Flask(__name__)
DB = os.environ.get("DB_PATH", "bus.db")
IST = timezone(timedelta(hours=5, minutes=30))
SEATS = 32

CITIES = {
    "Bengaluru": (12.97, 77.59), "Chennai": (13.08, 80.27),
    "Coimbatore": (11.02, 76.96), "Madurai": (9.93, 78.12),
    "Salem": (11.66, 78.15), "Tirunelveli": (8.71, 77.76),
    "Trichy": (10.79, 78.70),
}
# id: (operator, type, departure, fare per km)
BUSES = {
    1: ("Kaveri Travels", "AC Seater", "06:00", 2.0),
    2: ("Vaigai Express", "Non-AC Seater", "13:30", 1.3),
    3: ("Nilgiri Lines", "AC Seater", "21:45", 2.3),
}


def db():
    conn = sqlite3.connect(DB)
    conn.executescript(
        "CREATE TABLE IF NOT EXISTS tickets (pnr TEXT PRIMARY KEY, src TEXT, dst TEXT,"
        " day TEXT, bus INTEGER, name TEXT, phone TEXT, total INTEGER);"
        "CREATE TABLE IF NOT EXISTS seats (trip TEXT, seat INTEGER, pnr TEXT,"
        " UNIQUE(trip, seat));"
        "CREATE TABLE IF NOT EXISTS cancellations (pnr TEXT, reason TEXT);"
        "CREATE TABLE IF NOT EXISTS passengers (pnr TEXT, seat INTEGER, name TEXT,"
        " age INTEGER, gender TEXT);")
    return conn


def trip_info(src, dst, day, bus):
    """Return the trip details, or stop with an error if the request is invalid."""
    if src not in CITIES or dst not in CITIES or src == dst or bus not in BUSES:
        abort(400, "Choose two different cities and a bus.")
    now = datetime.now(IST)
    try:
        start = datetime.fromisoformat(f"{day}T{BUSES[bus][2]}").replace(tzinfo=IST)
    except ValueError:
        abort(400, "Choose a valid date.")
    if start.date() > now.date() + timedelta(days=60):
        abort(400, "Booking opens 60 days before travel.")
    (a, b), (c, d) = CITIES[src], CITIES[dst]
    km = math.hypot(a - c, b - d) * 111 * 1.25  # rough road distance
    mins = int(km / 50 * 60)
    end = start + timedelta(minutes=mins)
    operator, kind, dep, rate = BUSES[bus]
    return dict(src=src, dst=dst, day=day, bus=bus, operator=operator, kind=kind,
                dep=dep, arr=end.strftime("%H:%M"), next_day=end.date() > start.date(),
                duration=f"{mins // 60}h {mins % 60}m", fare=int(km * rate // 10 * 10),
                gone=start <= now, key=f"{day}|{src}|{dst}|{bus}")


def taken(conn, key):
    return {r[0] for r in conn.execute("SELECT seat FROM seats WHERE trip = ?", (key,))}


TOP = """<!doctype html>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bus Reservation System</title>
<style>
body{font-family:system-ui,sans-serif;margin:0;background:#eef1f6;color:#14213d}
header{background:#14213d;color:#fff;padding:12px 16px;display:flex;justify-content:space-between}
header a{color:#fff;text-decoration:none;font-weight:700}
.road{position:relative;height:72px;overflow:hidden;background:#bfe3ff;border-bottom:10px solid #444}
.bus{position:absolute;bottom:8px;left:-130px;width:120px;height:46px;background:#d62828;border-radius:10px 18px 6px 6px;animation:drive 7s linear infinite}
.bus i{position:absolute;top:8px;left:10px;width:98px;height:16px;background:repeating-linear-gradient(90deg,#fff 0 18px,#d62828 18px 26px)}
.bus b{position:absolute;bottom:-9px;left:16px;width:18px;height:18px;border-radius:50%;background:#222;border:3px solid #bbb;box-sizing:border-box}
.bus b+b{left:86px}
@keyframes drive{to{left:100%}}
.bus b{background:conic-gradient(#222 25%,#888 0 50%,#222 0 75%,#888 0);animation:spin .6s linear infinite}
.lines{position:absolute;bottom:0;left:0;right:-80px;height:3px;background:repeating-linear-gradient(90deg,#fff 0 40px,transparent 40px 80px);animation:lines .6s linear infinite}
.cloud,.tree{position:absolute;left:100%;animation:pass 18s linear infinite}
.cloud{top:10px;width:60px;height:18px;border-radius:20px;background:#fff}
.tree{bottom:0;width:0;height:0;border:14px solid transparent;border-top:0;border-bottom:38px solid #2a7d46;animation-duration:9s}
.late{animation-delay:-5s}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes lines{to{transform:translateX(-80px)}}
@keyframes pass{from{left:100%}to{left:-80px}}
.print{animation:print 1.4s ease-out}
@keyframes print{from{clip-path:inset(0 0 100% 0);transform:translateY(-30px)}to{clip-path:inset(0);transform:none}}
.tick{display:block;width:72px;margin:auto;fill:none;stroke:#2a9d4b;stroke-width:5}
.tick *{stroke-dasharray:160;stroke-dashoffset:160;animation:draw .8s 1.2s forwards}
@keyframes draw{to{stroke-dashoffset:0}}
@media (prefers-reduced-motion:reduce){.bus,.bus b,.lines,.print,.tick *{animation:none}.bus{left:10px}.tick *{stroke-dashoffset:0}.cloud,.tree{display:none}}
main{max-width:720px;margin:auto;padding:16px}
.card{background:#fff;border-radius:10px;padding:16px;margin-bottom:12px}
label{display:inline-block;margin:0 10px 10px 0}
input,select,button,.btn{font:inherit;padding:10px;border:1px solid #aab;border-radius:6px}
label input,label select{display:block}
button,.btn{background:#d62828;color:#fff;border:0;font-weight:700;text-decoration:none;cursor:pointer}
.row{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px}
.map{display:grid;grid-template-columns:repeat(2,52px) 28px repeat(2,52px);gap:8px;justify-content:center;margin:12px 0}
.map label{margin:0}.map input{position:absolute;opacity:0}
.map span{display:block;text-align:center;padding:10px 0;border:2px solid #2a9d4b;border-radius:8px;cursor:pointer}
.map input:checked+span{background:#2a9d4b;color:#fff}
.map input:disabled+span{background:#ccc;border-color:#ccc;cursor:not-allowed}
.map input:focus-visible+span{outline:3px solid #14213d}
fieldset{border:1px solid #aab;border-radius:8px;margin:0 0 10px}
table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ccd;padding:6px;text-align:left}
@media print{header,.road,.btn,button,a{display:none}*{animation:none!important}.tick *{stroke-dashoffset:0}body{background:#fff}}
</style>
<header><a href="/">Bus Reservation System</a><a href="/manage">My ticket</a></header>
<div class="road" aria-hidden="true"><span class="cloud"></span><span class="cloud late"></span><span class="tree"></span><span class="tree late"></span><span class="lines"></span><div class="bus"><i></i><b></b><b></b></div></div>
<main>
"""

HOME = """<div class="card"><h2>Where are you going?</h2>
<form action="/search">
<label>From <select name="from" required><option value="">Choose city</option>
{% for c in cities %}<option>{{ c }}</option>{% endfor %}</select></label>
<label>To <select name="to" required><option value="">Choose city</option>
{% for c in cities %}<option>{{ c }}</option>{% endfor %}</select></label>
<label>Travel date <input type="date" name="date" value="{{ today }}" min="{{ today }}" max="{{ last }}" required></label>
<button>Search buses</button></form></div>"""

RESULTS = """<h2>{{ src }} to {{ dst }}, {{ day }}</h2>
<form action="/search" class="card">
<input type="hidden" name="from" value="{{ src }}"><input type="hidden" name="to" value="{{ dst }}"><input type="hidden" name="date" value="{{ day }}">
<label>Bus type <select name="type">{% for v, text in [("", "All"), ("AC", "AC"), ("Non-AC", "Non-AC")] %}<option value="{{ v }}" {% if v == kind %}selected{% endif %}>{{ text }}</option>{% endfor %}</select></label>
<label>Sort by <select name="sort"><option value="dep">Departure time</option><option value="fare" {% if sort == "fare" %}selected{% endif %}>Lowest fare</option></select></label>
<button>Apply</button></form>
{% for t, left in trips %}<div class="card row">
<div><b>{{ t.operator }}</b><br>{{ t.kind }}</div>
<div>{{ t.dep }} to {{ t.arr }}{% if t.next_day %} (next day){% endif %}<br>{{ t.duration }}</div>
<div><b>₹{{ t.fare }}</b><br>{{ left }} seats left</div>
{% if left %}<a class="btn" href="{{ url_for('seats', bus=t.bus, date=day, **{'from': src, 'to': dst}) }}">Select seats</a>
{% else %}<b>Sold out</b>{% endif %}
</div>{% else %}<p>No matching buses on this date. <a href="/">Pick another date</a>.</p>{% endfor %}"""

SEATMAP = """<div class="card"><h2>{{ t.operator }}</h2>
<p>{{ t.src }} to {{ t.dst }}, {{ t.day }} at {{ t.dep }}. ₹{{ t.fare }} per seat.</p>
<form method="post" action="/book">
<input type="hidden" name="from" value="{{ t.src }}"><input type="hidden" name="to" value="{{ t.dst }}">
<input type="hidden" name="date" value="{{ t.day }}"><input type="hidden" name="bus" value="{{ t.bus }}">
<p>Pick up to 6 seats. Grey seats are booked.</p>
<div class="map">{% for s in range(1, total_seats + 1) %}
<label><input type="checkbox" name="seat" value="{{ s }}" {% if s in booked %}disabled{% endif %}><span>{{ s }}</span></label>
{% if s % 4 == 2 %}<div></div>{% endif %}{% endfor %}</div>
<p><b id="sum" aria-live="polite">No seats selected</b></p>
{% for s in range(1, total_seats + 1) if s not in booked %}
<fieldset id="p{{ s }}" hidden disabled><legend>Passenger in seat {{ s }}</legend>
<label>Name <input name="name_{{ s }}" required maxlength="50"></label>
<label>Age <input type="number" name="age_{{ s }}" min="1" max="120" required></label>
<label>Gender <select name="gender_{{ s }}" required><option value="">Choose</option><option>Female</option><option>Male</option><option>Other</option></select></label>
</fieldset>{% endfor %}
<label>Mobile number <input name="phone" required pattern="[0-9]{10}" inputmode="numeric" title="10 digits"></label>
<p>Pay at boarding.</p><button>Confirm booking</button></form></div>
<script>
const boxes=[...document.querySelectorAll('[name=seat]')];
boxes.forEach(b=>b.onchange=()=>{
 let n=boxes.filter(x=>x.checked);
 if(n.length>6){b.checked=false;n=n.filter(x=>x!==b)}
 boxes.forEach(x=>{const p=document.getElementById('p'+x.value);if(p){p.hidden=p.disabled=!x.checked}});
 document.getElementById('sum').textContent=n.length?'Seats '+n.map(x=>x.value).join(', ')+', total ₹'+n.length*{{ t.fare }}:'No seats selected';
});
</script>"""

TICKET = """<div class="card print">
{% if fresh %}<svg class="tick" viewBox="0 0 52 52" aria-hidden="true"><circle cx="26" cy="26" r="23"/><path d="M15 27l8 8 15-17"/></svg>{% endif %}
<h2>{{ "Booking confirmed" if fresh else "Your ticket" }}</h2>
<p>Ticket number (keep it safe): <b>{{ tk[0] }}</b></p>
<p><b>{{ t.src }} to {{ t.dst }}</b><br>{{ t.day }}, departs {{ t.dep }}<br>{{ t.operator }}, {{ t.kind }}</p>
<table><tr><th>Seat</th><th>Name</th><th>Age</th><th>Gender</th></tr>
{% for p in people %}<tr><td>{{ p[0] }}</td><td>{{ p[1] }}</td><td>{{ p[2] }}</td><td>{{ p[3] }}</td></tr>{% endfor %}</table>
<p>Seats: {{ nums }}<br>Total: ₹{{ tk[7] }}</p>
<button type="button" onclick="window.print()">Download / print PDF</button> <a class="btn" href="{{ url_for('cancel_form', pnr=tk[0]) }}">Cancel ticket</a> <a href="/">Back to home</a></div>"""

REASONS = ["Change of plans", "Booked the wrong date or bus", "Found another option",
           "Health or family reason", "Other"]

CANCEL = """<div class="card"><h2>Cancel ticket {{ pnr }}?</h2>
<form method="post"><label>Reason for cancellation <select name="reason" required>
<option value="">Choose a reason</option>{% for r in reasons %}<option>{{ r }}</option>{% endfor %}</select></label>
<p><button>Yes, cancel my ticket</button> <a href="{{ url_for('manage', pnr=pnr) }}">Keep my ticket</a></p></form></div>"""

CANCELLED = """<div class="card"><h2>Your ticket has been cancelled</h2>
<p>Ticket {{ pnr }} is cancelled and your seats are released.</p>
<p>Thank you for choosing us. We hope you visit again!</p>
<a class="btn" href="/">Back to home</a></div>"""

MANAGE = """<div class="card"><h2>Find my ticket</h2>
{% if msg %}<p><b>{{ msg }}</b></p>{% endif %}
<form action="/manage"><label>Ticket number <input name="pnr" required></label>
<button>Show ticket</button></form></div>"""


ADMIN = """<div class="card"><h2>Admin</h2>
<p>Active bookings: <b>{{ tickets|length }}</b><br>Booked value: <b>₹{{ tickets|sum(attribute=5) }}</b><br>Cancellations: <b>{{ reasons|sum(attribute=1) }}</b></p></div>
<div class="card"><h3>Bookings</h3><table><tr><th>Ticket</th><th>Route</th><th>Date</th><th>Name</th><th>Total</th></tr>
{% for t in tickets %}<tr><td>{{ t[0] }}</td><td>{{ t[1] }} to {{ t[2] }}</td><td>{{ t[3] }}</td><td>{{ t[4] }}</td><td>₹{{ t[5] }}</td></tr>{% endfor %}</table></div>
<div class="card"><h3>Cancellation reasons</h3>{% for r in reasons %}<p>{{ r[0] }}: {{ r[1] }}</p>{% else %}<p>No cancellations yet.</p>{% endfor %}</div>"""


def page(body, **values):
    return render_template_string(TOP + body + "</main>", **values)


@app.get("/")
def home():
    today = datetime.now(IST).date()
    return page(HOME, cities=CITIES, today=today, last=today + timedelta(days=60))


@app.get("/search")
def search():
    a = request.args
    src, dst, day = a.get("from"), a.get("to"), a.get("date", "")
    conn = db()
    trips = [trip_info(src, dst, day, i) for i in BUSES]
    trips = [(t, SEATS - len(taken(conn, t["key"]))) for t in trips if not t["gone"]]
    conn.close()
    kind, sort = a.get("type", ""), a.get("sort", "dep")
    if kind in ("AC", "Non-AC"):
        trips = [x for x in trips if x[0]["kind"].split()[0] == kind]
    trips.sort(key=lambda x: x[0]["fare" if sort == "fare" else "dep"])
    return page(RESULTS, kind=kind, sort=sort, trips=trips, src=src, dst=dst, day=day)


@app.get("/seats")
def seats():
    a = request.args
    t = trip_info(a.get("from"), a.get("to"), a.get("date", ""), a.get("bus", type=int))
    if t["gone"]:
        abort(400, "This bus has already left.")
    conn = db()
    booked = taken(conn, t["key"])
    conn.close()
    return page(SEATMAP, t=t, booked=booked, total_seats=SEATS)


@app.post("/book")
def book():
    f = request.form
    t = trip_info(f.get("from"), f.get("to"), f.get("date", ""), f.get("bus", type=int))
    chosen = set(f.getlist("seat", type=int))
    phone = f.get("phone", "")
    people = [(s, f.get(f"name_{s}", "").strip()[:50], f.get(f"age_{s}", type=int),
               f.get(f"gender_{s}")) for s in sorted(chosen)]
    if (t["gone"] or not 1 <= len(chosen) <= 6 or not chosen <= set(range(1, SEATS + 1))
            or any(not n or age is None or not 1 <= age <= 120
                   or g not in ("Female", "Male", "Other") for _, n, age, g in people)
            or not re.fullmatch(r"[0-9]{10}", phone)):
        abort(400, "Select 1 to 6 seats and fill in each passenger and a 10-digit number.")
    pnr = secrets.token_hex(5).upper()
    conn = db()
    try:
        with conn:  # all seats are saved together, or none
            conn.executemany("INSERT INTO seats VALUES (?, ?, ?)",
                             [(t["key"], s, pnr) for s in chosen])
            conn.execute("INSERT INTO tickets VALUES (?,?,?,?,?,?,?,?)",
                         (pnr, t["src"], t["dst"], t["day"], t["bus"], people[0][1], phone,
                          t["fare"] * len(chosen)))
            conn.executemany("INSERT INTO passengers VALUES (?,?,?,?,?)",
                             [(pnr, *p) for p in people])
    except sqlite3.IntegrityError:
        abort(409, "One of those seats was just booked. Go back and pick another.")
    finally:
        conn.close()
    return redirect(url_for("manage", pnr=pnr, new=1))


@app.get("/manage")
def manage():
    pnr = request.args.get("pnr", "").strip().upper()
    if not pnr:
        return page(MANAGE, msg=request.args.get("msg"))
    conn = db()
    tk = conn.execute("SELECT * FROM tickets WHERE pnr = ?", (pnr,)).fetchone()
    nums = [str(r[0]) for r in conn.execute(
        "SELECT seat FROM seats WHERE pnr = ? ORDER BY seat", (pnr,))]
    people = conn.execute("SELECT seat, name, age, gender FROM passengers"
                          " WHERE pnr = ? ORDER BY seat", (pnr,)).fetchall()
    conn.close()
    if not tk:
        return page(MANAGE, msg="No ticket with that number. Check it and try again.")
    t = trip_info(tk[1], tk[2], tk[3], tk[4])
    return page(TICKET, people=people, fresh=request.args.get("new"), tk=tk, t=t, nums=", ".join(nums))


@app.route("/cancel/<pnr>", methods=["GET", "POST"])
def cancel_form(pnr):
    conn = db()
    try:
        if not conn.execute("SELECT 1 FROM tickets WHERE pnr = ?", (pnr,)).fetchone():
            abort(404, "No active ticket with that number.")
        if request.method == "GET":
            return page(CANCEL, pnr=pnr, reasons=REASONS)
        reason = request.form.get("reason")
        if reason not in REASONS:
            abort(400, "Choose a reason for cancellation.")
        with conn:
            conn.execute("DELETE FROM seats WHERE pnr = ?", (pnr,))
            conn.execute("DELETE FROM passengers WHERE pnr = ?", (pnr,))
            conn.execute("DELETE FROM tickets WHERE pnr = ?", (pnr,))
            conn.execute("INSERT INTO cancellations VALUES (?, ?)", (pnr, reason))
        return page(CANCELLED, pnr=pnr)
    finally:
        conn.close()


@app.get("/admin")
def admin():
    password = os.environ.get("ADMIN_PASSWORD")
    if not password:
        abort(503, "Admin page is off. Set ADMIN_PASSWORD to turn it on.")
    auth = request.authorization
    if not (auth and auth.username == "admin" and secrets.compare_digest(
            (auth.password or "").encode(), password.encode())):
        return "Login required", 401, {"WWW-Authenticate": 'Basic realm="Admin"'}
    conn = db()
    tickets = conn.execute("SELECT pnr, src, dst, day, name, total FROM tickets ORDER BY day").fetchall()
    reasons = conn.execute("SELECT reason, COUNT(*) FROM cancellations GROUP BY reason").fetchall()
    conn.close()
    return page(ADMIN, tickets=tickets, reasons=reasons)


@app.get("/health")
def health():
    return {"status": "ok"}
