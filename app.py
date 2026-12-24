"""Home Ease - home care booking app."""
import os
import re
import secrets
import sqlite3
from datetime import datetime, date

from flask import Flask, abort, g, redirect, render_template, request, session


app = Flask(__name__)
BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "homeease.db")
SUPPORT_PHONE = "+910000000000"

keyfile = os.path.join(BASE, "secret.key")
if not os.path.exists(keyfile):
    with open(keyfile, "w", encoding="utf-8") as f:
        f.write(secrets.token_hex(32))
with open(keyfile, encoding="utf-8") as f:
    app.secret_key = f.read()

SERVICES = {
    "cleaning": ("Home Cleaning", "घर की सफ़ाई", 149, "🧹"),
    "cooking": ("Cooking Services", "खाना बनाना", 179, "🍳"),
    "babysitting": ("Babysitting", "बच्चों की देखभाल", 199, "👶"),
    "elderly": ("Elderly Care", "बुज़ुर्ग देखभाल", 250, "🧑‍🦳"),
    "patient": ("Patient Care", "मरीज़ की देखभाल", 199, "🩺"),
    "laundry": ("Laundry", "कपड़े धोना", 149, "👕"),
}

TEXT = {
    k: (e, h)
    for k, e, h in [
        line.split("|")
        for line in """
pack|Package offers|पैकेज ऑफ़र
p2|Any 2 services: 10% OFF|कोई भी 2 सेवाएँ: 10% छूट
p3|3 or more services: 15% OFF|3 या अधिक सेवाएँ: 15% छूट
add|Add more services (same date and hours)|और सेवाएँ जोड़ें (वही तारीख़ और घंटे)
best|Offers are not combined. You get the bigger discount.|ऑफ़र जुड़ते नहीं हैं। आपको बड़ी छूट मिलेगी।
tagline|Quality Care, Comfort at Your Doorstep|अच्छी देखभाल, आपके घर पर
h1|Book Trusted|भरोसेमंद
h2|Home Services|घरेलू सेवाएँ
h3|in Just a Few Clicks!|आसानी से बुक करें!
safe|✔ Verified • Safe|✔ सत्यापित • सुरक्षित
book|Book Now|बुक करें
services|Our Services|हमारी सेवाएँ
all|See All|सभी देखें
off|Get 20% OFF|20% की छूट पाएँ
first|on your first booking!|पहली बुकिंग पर!
code|Use Code|कोड
why|Why Choose HomeEase?|HomeEase क्यों चुनें?
w1|Verified Professionals|सत्यापित कर्मचारी
w2|Quick Booking|तुरंत बुकिंग
w3|24/7 Support|24/7 सहायता
w4|Affordable Pricing|किफ़ायती दाम
popular|Popular Packages|लोकप्रिय पैकेज
hr|/hr|/घंटा
home|Home|होम
bookings|My Bookings|मेरी बुकिंग
support|Support|सहायता
profile|Profile|प्रोफ़ाइल
service|Service|सेवा
name|Your name|आपका नाम
phone|Mobile number (10 digits)|मोबाइल नंबर (10 अंक)
address|Full address|पूरा पता
date|Date|तारीख़
time|Time|समय
hours|How many hours?|कितने घंटे?
notes|Care needs (illness, age, medicines)|ज़रूरतें (बीमारी, उम्र, दवाइयाँ)
promo|Promo code (optional)|प्रोमो कोड (वैकल्पिक)
confirm|Confirm booking|बुकिंग पक्की करें
pay|Pay after the service.|भुगतान सेवा के बाद करें।
done|Booking request saved.|आपकी बुकिंग दर्ज हो गई है।
empty|No bookings yet. Tap Home to book a service.|अभी कोई बुकिंग नहीं है। सेवा बुक करने के लिए होम दबाएँ।
cancel|Cancel booking|बुकिंग रद्द करें
cancelled|Cancelled|रद्द
pending|Requested|अनुरोध भेजा गया
call|Call us|हमें कॉल करें
save|Save details|जानकारी सहेजें
saved|Details saved.|जानकारी सहेज ली गई।
noalert|No new notifications.|कोई नई सूचना नहीं है।
e_form|Please fill all fields correctly. Choose a future time.|कृपया सभी जानकारी सही भरें। आगे का समय चुनें।
e_code|This code works only as HOME20 on your first booking.|केवल HOME20 कोड, पहली बुकिंग पर ही चलेगा।
""".strip().splitlines()
    ]
}


def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close(_):
    if "db" in g:
        g.db.close()


with sqlite3.connect(DB) as c:
    c.execute(
        """CREATE TABLE IF NOT EXISTS bookings(
        id INTEGER PRIMARY KEY, user TEXT, service TEXT, name TEXT, phone TEXT,
        address TEXT, date TEXT, time TEXT, hours INTEGER, notes TEXT,
        total INTEGER, status TEXT DEFAULT 'pending')"""
    )


@app.before_request
def setup():
    session.permanent = True
    session.setdefault("uid", secrets.token_hex(16))
    session.setdefault("token", secrets.token_hex(16))
    if request.method == "POST" and request.form.get("token") != session["token"]:
        abort(400)


def page(view, **kw):
    i = 1 if session.get("lang") == "hi" else 0
    return render_template(
        "index.html",
        view=view,
        i=i,
        t={k: v[i] for k, v in TEXT.items()},
        S=SERVICES,
        me=session.get("me", {}),
        token=session["token"],
        phone=SUPPORT_PHONE,
        today=date.today().isoformat(),
        **kw,
    )


@app.route("/")
def home():
    return page("home")


@app.route("/lang/<code>")
def lang(code):
    session["lang"] = "hi" if code == "hi" else "en"
    back = request.args.get("back", "/")
    return redirect(back if re.fullmatch(r"/[a-z/]*", back) else "/")


def person(f):
    return {k: f.get(k, "").strip()[:300] for k in ("name", "phone", "address")}


def valid(p):
    return all(p.values()) and re.fullmatch(r"[6-9]\d{9}", p["phone"])


@app.route("/book/<key>", methods=["GET", "POST"])
def book(key):
    if key not in SERVICES:
        abort(404)
    if request.method == "GET":
        return page("book", key=key, f=session.get("me", {}), picked=[])
    f = request.form
    p = person(request.form)
    error = None
    try:
        hours = int(f["hours"])
        when = datetime.fromisoformat(f"{f['date']}T{f['time']}")
        if not (valid(p) and 1 <= hours <= 12 and when > datetime.now()):
            error = "e_form"
    except (KeyError, ValueError, TypeError):
        error = "e_form"
    code = f.get("promo", "").strip().upper()
    used = db().execute(
        "SELECT 1 FROM bookings WHERE (user=? OR phone=?) AND status!='cancelled'",
        (session["uid"], p["phone"]),
    ).fetchone()
    if not error and code and (code != "HOME20" or used):
        error = "e_code"
    keys = list(dict.fromkeys([key] + [k for k in f.getlist("extra") if k in SERVICES]))
    if error:
        return page("book", key=key, f=f, error=error, picked=keys)
    discount = {1: 0, 2: 10}.get(len(keys), 15)
    if code:
        discount = max(discount, 20)
    total = round(
        sum(SERVICES[k][2] for k in keys)
        * hours
        * (100 - discount)
        / 100
    )
    db().execute(
        """INSERT INTO bookings
        (user,service,name,phone,address,date,time,hours,notes,total)
        VALUES(?,?,?,?,?,?,?,?,?,?)""",
        (
            session["uid"],
            ",".join(keys),
            p["name"],
            p["phone"],
            p["address"],
            f["date"],
            f["time"],
            hours,
            f.get("notes", "")[:500],
            total,
        ),
    )
    db().commit()
    session["me"] = p
    return redirect("/bookings?done=1")


@app.route("/bookings")
def bookings():
    rows = db().execute(
        "SELECT * FROM bookings WHERE user=? ORDER BY id DESC",
        (session["uid"],),
    ).fetchall()
    return page("bookings", rows=rows, msg="done" if request.args.get("done") else None)


@app.route("/cancel/<int:bid>", methods=["POST"])
def cancel(bid):
    db().execute(
        "UPDATE bookings SET status='cancelled' WHERE id=? AND user=?",
        (bid, session["uid"]),
    )
    db().commit()
    return redirect("/bookings")


@app.route("/profile", methods=["GET", "POST"])
def profile():
    if request.method == "GET":
        return page("profile", f=session.get("me", {}))
    p = person(request.form)
    if not valid(p):
        return page("profile", f=p, error="e_form")
    session["me"] = p
    return page("profile", f=p, msg="saved")


@app.route("/support")
def support():
    return page("support")


@app.route("/alerts")
def alerts():
    return page("alerts")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
