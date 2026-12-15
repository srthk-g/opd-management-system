from flask import Flask, render_template, request, redirect, session
from functools import wraps
from datetime import timedelta
import os
import hmac
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
_secret_key = os.environ.get("SECRET_KEY")
if not _secret_key and os.environ.get("FLASK_ENV") == "production":
    raise RuntimeError("SECRET_KEY must be configured in production.")
app.secret_key = _secret_key or os.urandom(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("FLASK_ENV") == "production",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
)

def hash_password(password):
    return generate_password_hash(password, method="scrypt")

def verify_password(stored, password):
    if not stored:
        return False
    if stored.startswith(("scrypt:", "pbkdf2:")):
        return check_password_hash(stored, password)
    return hmac.compare_digest(stored, password)

def require_role(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if session.get("role") not in roles:
                return redirect("/login")
            return view(*args, **kwargs)
        return wrapped
    return decorator


# DATABASE CONNECTION
def get_db():
    conn = sqlite3.connect("hospital.db", timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


# HOME PAGE
@app.route("/")
def home():
    return render_template("index.html")


# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        user_id = request.form.get("user_id")
        password = request.form.get("password")

        db = get_db()

        user = db.execute("SELECT * FROM users WHERE user_id=?", (user_id,)).fetchone()
        if user and verify_password(user["password"], password):
            if not user["password"].startswith(("scrypt:", "pbkdf2:")):
                db.execute("UPDATE users SET password=? WHERE user_id=?", (hash_password(password), user_id))
                db.commit()
            session.clear()
            session.permanent = True
            session["user_id"] = user["user_id"]
            session["role"] = user["role"].lower()
            role = session["role"]

            if role == "patient":
                return redirect("/patient_dashboard")

            elif role == "doctor":
                return redirect("/doctor_dashboard")

            elif role == "inventory":
                return redirect("/inventory_dashboard")

        return "Invalid login"

    return render_template("login.html")


# LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


# PATIENT DASHBOARD
@app.route("/patient_dashboard")
@require_role("patient")
def patient_dashboard():
    return render_template("patient_dashboard.html")


# DOCTOR DASHBOARD
@app.route("/doctor_dashboard")
@require_role("doctor")
def doctor_dashboard():

    db = get_db()

    appointments = db.execute(
        "SELECT * FROM appointments WHERE doctor_id=?", (session["user_id"],)
    ).fetchall()

    return render_template(
        "doctor_dashboard.html",
        appointments=appointments
    )


# INVENTORY DASHBOARD
@app.route("/inventory_dashboard")
@require_role("inventory")
def inventory_dashboard():

    db = get_db()

    medicines = db.execute(
        "SELECT * FROM medicines"
    ).fetchall()

    store_items = db.execute(
        "SELECT * FROM store_items"
    ).fetchall()

    return render_template(
        "inventory_dashboard.html",
        medicines=medicines,
        store_items=store_items
    )


# REGISTER PATIENT
@app.route("/register_patient", methods=["GET","POST"])
def register_patient():

    if request.method == "POST":

        user_id = request.form["user_id"]
        password = request.form["password"]
        name = request.form["name"]
        age = request.form["age"]
        gender = request.form["gender"]
        phone = request.form["phone"]
        address = request.form["address"]

        db = get_db()

        # 🔹 CHECK FOR DUPLICATE USER ID
        existing = db.execute(
            "SELECT * FROM users WHERE user_id=?",
            (user_id,)
        ).fetchone()

        if existing:
            return "User ID already taken. Please try another."

        # 🔹 INSERT LOGIN ACCOUNT
        db.execute(
            "INSERT INTO users (user_id, password, role) VALUES (?, ?, ?)",
            (user_id, hash_password(password), "patient")
        )

        # 🔹 INSERT PATIENT DETAILS
        db.execute(
            "INSERT INTO patients VALUES (?,?,?,?,?,?)",
            (user_id, name, age, gender, phone, address)
        )

        db.commit()

        return redirect("/login")

    return render_template("register_patient.html")


# BOOK APPOINTMENT (FIXED)
@app.route("/book_appointment", methods=["GET","POST"])
@require_role("patient")
def book_appointment():

    db = get_db()

    doctors = db.execute("SELECT * FROM doctors").fetchall()

    if request.method == "POST":

        patient_id = session["user_id"]
        doctor_id = request.form["doctor_id"]
        appointment_date = request.form["appointment_date"]
        appointment_time = request.form["appointment_time"]


        db.execute(
        "INSERT INTO appointments (patient_id, doctor_id, appointment_date, appointment_time, status) VALUES (?,?,?,?,?)",
        (patient_id, doctor_id, appointment_date, appointment_time, "Scheduled")
        )

        db.commit()

        return redirect("/patient_dashboard")

    return render_template("appointments.html", doctors=doctors)


# VIEW APPOINTMENTS
@app.route("/appointments")
@require_role("doctor")
def appointments():

    db = get_db()

    appointments = db.execute(
        "SELECT * FROM appointments"
    ).fetchall()

    return render_template("view_appointments.html", appointments=appointments)


# ADD VISIT
@app.route("/add_visit", methods=["GET", "POST"])
@require_role("doctor")
def add_visit():

    if request.method == "POST":

        patient_id = request.form["patient_id"]
        doctor_id = session["user_id"]
        date = request.form["date"]
        diagnosis = request.form["diagnosis"]
        treatment = request.form["treatment"]

        db = get_db()

        db.execute(
        "INSERT INTO visits (patient_id, doctor_id, visit_date, diagnosis, treatment) VALUES (?,?,?,?,?)",
        (patient_id, doctor_id, date, diagnosis, treatment)
        )

        db.commit()

        return redirect("/doctor_dashboard")

    return render_template("add_visit.html")


# ADMIT PATIENT
@app.route("/admit_patient", methods=["GET", "POST"])
@require_role("inventory")
def admit_patient():

    db = get_db()

    beds = db.execute(
        "SELECT * FROM beds WHERE status='available'"
    ).fetchall()

    if request.method == "POST":

        patient_id = request.form["patient_id"]
        bed_id = request.form["bed_id"]
        date = request.form["date"]

        db.execute(
        "INSERT INTO admissions (patient_id, bed_id, admission_date) VALUES (?,?,?)",
        (patient_id, bed_id, date)
        )
        

        db.execute(
            "UPDATE beds SET status='occupied' WHERE bed_id=?",
            (bed_id,)
        )

        db.commit()

        return redirect("/patient_dashboard")

    return render_template("admit_patient.html", beds=beds)

@app.route("/view_medicines")
@require_role("patient", "doctor", "inventory")
def view_medicines():

    db = get_db()

    medicines = db.execute(
        "SELECT * FROM medicines"
    ).fetchall()

    return render_template("view_medicines.html", medicines=medicines)


@app.route("/view_consumables")
@require_role("patient", "doctor", "inventory")
def view_consumables():

    db = get_db()

    consumables = db.execute(
        "SELECT * FROM store_items"
    ).fetchall()

    return render_template("view_consumables.html", consumables=consumables)


@app.route("/update_stock", methods=["GET","POST"])
@require_role("inventory")
def update_stock():

    if request.method == "POST":

        item_id = request.form["item_id"]
        stock = request.form["stock"]

        db = get_db()

        db.execute(
        "UPDATE store_items SET stock=? WHERE item_id=?",
        (stock, item_id)
        )

        db.commit()

    return render_template("update_stock.html")


# RUN SERVER
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
