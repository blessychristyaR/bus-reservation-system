import os
import sqlite3
from flask import Flask, request, redirect, render_template_string

app = Flask(__name__)
DB = os.environ.get("DB_PATH", "bus.db")

BUSES = {
    1: ("Trichy to Chennai", "06:00", 450),
    2: ("Trichy to Bengaluru", "21:30", 650),
    3: ("Trichy to Madurai", "09:15", 180),
}
SEATS = 20


def db():
    conn = sqlite3.connect(DB)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS bookings ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, bus INTEGER, seat INTEGER, "
        "name TEXT, UNIQUE(bus, seat))"
    )
    return conn


PAGE = """<!doctype html>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bus Reservation System</title>
<style>
body{font-family:system-ui,sans-serif;max-width:640px;margin:auto;padding:16px;background:#fff;color:#14213d}
h1{background:#ffca28;padding:16px;border-radius:12px 12px 4px 4px}
section{border-bottom:2px dashed #aaa;padding:12px 0}
input,select,button{padding:8px;margin:4px 4px 4px 0;font:inherit}
button{background:#14213d;color:#fff;border:0;border-radius:4px}
</style>
<h1>Bus Reservation System</h1>
{% if msg %}<p><b>{{ msg }}</b></p>{% endif %}
{% for id, bus in buses.items() %}
<section>
  <h3>{{ bus[0] }}</h3>
  <p>Departs {{ bus[1] }}, fare ₹{{ bus[2] }}</p>
  {% if free[id] %}
  <form method="post" action="/book">
    <input type="hidden" name="bus" value="{{ id }}">
    <input name="name" placeholder="Passenger name" required maxlength="50">
    <select name="seat">{% for s in free[id] %}<option>{{ s }}</option>{% endfor %}</select>
    <button>Book seat</button>
  </form>
  {% else %}<p>All seats are booked.</p>{% endif %}
</section>
{% endfor %}
<h2>Bookings</h2>
{% for b in bookings %}
<form method="post" action="/cancel/{{ b[0] }}">
  {{ b[3] }}, {{ buses[b[1]][0] }}, seat {{ b[2] }} <button>Cancel booking</button>
</form>
{% else %}<p>No bookings yet. Pick a bus above.</p>{% endfor %}
"""


@app.get("/")
def home():
    conn = db()
    rows = conn.execute("SELECT id, bus, seat, name FROM bookings").fetchall()
    conn.close()
    free = {
        i: [s for s in range(1, SEATS + 1)
            if not any(r[1] == i and r[2] == s for r in rows)]
        for i in BUSES
    }
    return render_template_string(
        PAGE, buses=BUSES, free=free, bookings=rows, msg=request.args.get("msg"))


@app.post("/book")
def book():
    bus = request.form.get("bus", type=int)
    seat = request.form.get("seat", type=int)
    name = request.form.get("name", "").strip()
    if bus not in BUSES or seat not in range(1, SEATS + 1) or not name:
        return "Invalid booking", 400
    conn = db()
    try:
        with conn:
            conn.execute("INSERT INTO bookings (bus, seat, name) VALUES (?, ?, ?)",
                         (bus, seat, name))
    except sqlite3.IntegrityError:
        return "Seat already booked", 409
    finally:
        conn.close()
    return redirect("/?msg=Seat+booked")


@app.post("/cancel/<int:booking_id>")
def cancel(booking_id):
    conn = db()
    with conn:
        conn.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
    conn.close()
    return redirect("/?msg=Booking+cancelled")


@app.get("/health")
def health():
    return {"status": "ok"}
