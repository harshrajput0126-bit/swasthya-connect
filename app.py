from flask import Flask, render_template, request, session, redirect
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
import secrets

from graft_pypi_swasthya_service.graft_config import GraftConfig
from graft_pypi_swasthya_service.swasthya_service import SwasthyaService


# Flask configuration
app = Flask(__name__)

app.secret_key = os.environ.get("FLASK_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("FLASK_SECRET_KEY environment variable is missing")


# Graftcode connection
GraftConfig.host = "ws://localhost:8081/ws"
GraftConfig.stateless = True


# Database path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "swasthya.db")


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# Database initialization
def init_db():

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT NOT NULL,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            mobile TEXT NOT NULL,
            reg_no TEXT,
            password TEXT NOT NULL DEFAULT '',
            password_hash TEXT,
            verified INTEGER DEFAULT 1
        )
    """)

    columns = [
        row["name"]
        for row in cursor.execute("PRAGMA table_info(users)").fetchall()
    ]

    if "password_hash" not in columns:
        cursor.execute(
            "ALTER TABLE users ADD COLUMN password_hash TEXT"
        )

    # Migrate old demo passwords to password hashes
    users = cursor.execute(
        "SELECT id, password FROM users WHERE password_hash IS NULL"
    ).fetchall()

    for user in users:
        old_password = user["password"] or secrets.token_urlsafe(32)

        cursor.execute(
            """
            UPDATE users
            SET password_hash = ?, password = ''
            WHERE id = ?
            """,
            (generate_password_hash(old_password), user["id"])
        )

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS prescriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_email TEXT NOT NULL,
            doctor_name TEXT NOT NULL,
            medicine TEXT NOT NULL,
            notes TEXT
        )
    """)

    conn.commit()
    conn.close()


init_db()


# Home page
@app.route("/")
def home():

    return render_template(
        "index.html",
        page="home",
        message=None
    )


# Graftcode connection test
@app.route("/graft-check")
def graft_check():

    try:
        result = SwasthyaService.health_check()
        return f"Graftcode Connection: {result}"

    except Exception:
        app.logger.exception("Graft connection failed")
        return "Graftcode connection failed", 503


# Registration
@app.route("/register", methods=["POST"])
def register():

    role = request.form.get("role", "").strip()
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    mobile = request.form.get("mobile", "").strip()
    reg_no = request.form.get("reg_no", "").strip()
    password = request.form.get("password", "")

    if role not in ["patient", "doctor"]:

        return render_template(
            "index.html",
            page="register",
            message="Invalid account type."
        )

    if not all([name, email, mobile, password]):

        return render_template(
            "index.html",
            page="register",
            role=role,
            message="Please fill all required fields."
        )

    # Graftcode registration validation
    # Password is never sent to Graftcode.
    try:

        validation_result = SwasthyaService.validate_patient_registration(
            name,
            email,
            mobile
        )

    except Exception:

        app.logger.exception("Graft registration validation failed")

        return render_template(
            "index.html",
            page="register",
            role=role,
            message="Validation service is unavailable. Please try again."
        )

    if (
        not isinstance(validation_result, str)
        or not validation_result.startswith("VALID:")
    ):

        error_message = (
            validation_result
            if isinstance(validation_result, str)
            else "Registration details could not be validated."
        )

        return render_template(
            "index.html",
            page="register",
            role=role,
            message=error_message
        )

    # Save account only after successful Graft validation
    password_hash = generate_password_hash(password)

    verified = 0 if role == "doctor" else 1

    conn = get_db()

    try:

        conn.execute("""
            INSERT INTO users
            (role, name, email, mobile, reg_no,
             password, password_hash, verified)
            VALUES (?, ?, ?, ?, ?, '', ?, ?)
        """, (
            role,
            name,
            email,
            mobile,
            reg_no,
            password_hash,
            verified
        ))

        conn.commit()

        if role == "doctor":
            msg = (
                "Registration successful! "
                "Please wait for admin approval before login."
            )
        else:
            msg = "Registration successful! You can now login."

        return render_template(
            "index.html",
            page="login",
            role=role,
            message=msg
        )

    except sqlite3.IntegrityError:

        return render_template(
            "index.html",
            page="register",
            role=role,
            message="This email is already registered."
        )

    finally:
        conn.close()


# Login
@app.route("/login", methods=["POST"])
def login():

    role = request.form.get("role")
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    conn = get_db()

    user = conn.execute("""
        SELECT * FROM users
        WHERE role = ? AND email = ?
    """, (role, email)).fetchone()

    if not user or not check_password_hash(
        user["password_hash"] or "",
        password
    ):

        conn.close()

        return render_template(
            "index.html",
            page="login",
            role=role,
            message="Incorrect email or password."
        )

    if user["role"] == "doctor" and user["verified"] == 0:

        conn.close()

        return render_template(
            "index.html",
            page="login",
            role=role,
            message="Your doctor account is waiting for admin approval."
        )

    session.clear()

    session["user_id"] = user["id"]
    session["role"] = user["role"]
    session["email"] = user["email"]
    session["name"] = user["name"]

    prescriptions = []
    pending_doctors = []

    if user["role"] == "patient":

        prescriptions = conn.execute("""
            SELECT * FROM prescriptions
            WHERE patient_email = ?
            ORDER BY id DESC
        """, (user["email"],)).fetchall()

    elif user["role"] == "doctor":

        prescriptions = conn.execute("""
            SELECT * FROM prescriptions
            WHERE doctor_name = ?
            ORDER BY id DESC
        """, (user["name"],)).fetchall()

    elif user["role"] == "admin":

        pending_doctors = conn.execute("""
            SELECT * FROM users
            WHERE role = 'doctor' AND verified = 0
        """).fetchall()

    conn.close()

    return render_template(
        "index.html",
        page="dashboard",
        user=user,
        prescriptions=prescriptions,
        pending_doctors=pending_doctors,
        message=None
    )


# Add prescription - doctor only
@app.route("/add-prescription", methods=["POST"])
def add_prescription():

    if session.get("role") != "doctor":
        return "Unauthorized", 403

    patient_email = request.form.get("patient_email", "").strip().lower()
    medicine = request.form.get("medicine", "").strip()
    notes = request.form.get("notes", "").strip()

    if not patient_email or not medicine:
        return "Patient email and medicine are required.", 400

    conn = get_db()

    patient = conn.execute("""
        SELECT id FROM users
        WHERE email = ? AND role = 'patient'
    """, (patient_email,)).fetchone()

    if not patient:

        conn.close()
        return "Patient not found", 404

    conn.execute("""
        INSERT INTO prescriptions
        (patient_email, doctor_name, medicine, notes)
        VALUES (?, ?, ?, ?)
    """, (
        patient_email,
        session["name"],
        medicine,
        notes
    ))

    conn.commit()

    user = conn.execute(
        "SELECT * FROM users WHERE id = ?",
        (session["user_id"],)
    ).fetchone()

    prescriptions = conn.execute("""
        SELECT * FROM prescriptions
        WHERE doctor_name = ?
        ORDER BY id DESC
    """, (session["name"],)).fetchall()

    conn.close()

    return render_template(
        "index.html",
        page="dashboard",
        user=user,
        prescriptions=prescriptions,
        message="New prescription saved successfully!"
    )


# Approve doctor - admin only
@app.route("/approve-doctor/<int:doc_id>", methods=["POST"])
def approve_doctor(doc_id):

    if session.get("role") != "admin":
        return "Unauthorized", 403

    conn = get_db()

    conn.execute("""
        UPDATE users
        SET verified = 1
        WHERE id = ? AND role = 'doctor'
    """, (doc_id,))

    conn.commit()

    admin_user = conn.execute(
        "SELECT * FROM users WHERE id = ?",
        (session["user_id"],)
    ).fetchone()

    pending_doctors = conn.execute("""
        SELECT * FROM users
        WHERE role = 'doctor' AND verified = 0
    """).fetchall()

    conn.close()

    return render_template(
        "index.html",
        page="dashboard",
        user=admin_user,
        pending_doctors=pending_doctors,
        message="Doctor approved successfully!"
    )


# Logout
@app.route("/logout")
def logout():

    session.clear()
    return redirect("/")


if __name__ == "__main__":

    app.run(debug=False)