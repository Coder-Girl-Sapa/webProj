import json
import smtplib
import ssl
from datetime import datetime
from email.message import EmailMessage
from functools import wraps
from urllib.parse import urlencode
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError

import mysql.connector
from flask import Flask, jsonify, redirect, render_template, request, session, url_for, flash
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from werkzeug.security import generate_password_hash, check_password_hash

from config import Config

app = Flask(__name__)
app.config.from_object(Config)
serializer = URLSafeTimedSerializer(app.config["SECRET_KEY"])

TOKEN_SALT = "email-verify-salt"
TOKEN_MAX_AGE_SECONDS = 60 * 60 * 24  # 24 hours


def get_db():
    return mysql.connector.connect(
        host=app.config["DB_HOST"],
        port=app.config["DB_PORT"],
        user=app.config["DB_USER"],
        password=app.config["DB_PASSWORD"],
        database=app.config["DB_NAME"],
        autocommit=False,
    )


def query_one(sql, params=None):
    db = get_db()
    try:
        cur = db.cursor(dictionary=True)
        cur.execute(sql, params or ())
        return cur.fetchone()
    finally:
        cur.close()
        db.close()


def execute(sql, params=None):
    db = get_db()
    try:
        cur = db.cursor(dictionary=True)
        cur.execute(sql, params or ())
        db.commit()
        return cur.lastrowid
    except Exception:
        db.rollback()
        raise
    finally:
        cur.close()
        db.close()


def login_required(view_func):
    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login first.", "error")
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)
    return wrapper


def make_verify_token(email):
    return serializer.dumps(email, salt=TOKEN_SALT)


def read_verify_token(token):
    return serializer.loads(token, salt=TOKEN_SALT, max_age=TOKEN_MAX_AGE_SECONDS)


def send_verification_email(email, username):
    token = make_verify_token(email)
    verify_url = url_for("verify_email", token=token, _external=True)

    subject = "Verify your F1 Design 7 account"
    body = f"""Hello {username},

Click this link to verify your account:
{verify_url}

This link expires in 24 hours.

If you did not register, ignore this email.
"""

    # For local classroom/demo work, the app still runs even if SMTP is not configured.
    # The verification URL is printed in the terminal so you can test the flow.
    if not app.config["SMTP_USER"] or not app.config["SMTP_PASSWORD"]:
        print("\n--- EMAIL NOT SENT: SMTP is not configured ---")
        print(f"Verification link for {email}: {verify_url}")
        print("--------------------------------------------\n")
        return False

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = app.config["MAIL_FROM"]
    message["To"] = email
    message.set_content(body)

    context = ssl.create_default_context()
    with smtplib.SMTP(app.config["SMTP_HOST"], app.config["SMTP_PORT"]) as server:
        server.starttls(context=context)
        server.login(app.config["SMTP_USER"], app.config["SMTP_PASSWORD"])
        server.send_message(message)
    return True


@app.context_processor
def inject_user():
    user = None
    if session.get("user_id"):
        user = {
            "id": session.get("user_id"),
            "username": session.get("username"),
            "email": session.get("email"),
        }
    return {"current_user": user}


@app.route("/")
def home():
    return render_template("home.html", title="Home")


@app.route("/writing")
def writing():
    return render_template("writing.html", title="Writing")


@app.route("/projects")
def projects():
    return render_template("projects.html", title="Projects")


@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html", title="Dashboard")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not username or not email or not password:
            flash("Please fill in every field.", "error")
            return render_template("register.html", title="Register")

        if len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
            return render_template("register.html", title="Register")

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("register.html", title="Register")

        existing = query_one("SELECT id, is_verified FROM users WHERE email = %s", (email,))
        if existing:
            flash("This email is already registered. Please login or resend verification.", "error")
            return redirect(url_for("login"))

        password_hash = generate_password_hash(password)
        execute(
            "INSERT INTO users (username, email, password_hash) VALUES (%s, %s, %s)",
            (username, email, password_hash),
        )
        email_sent = send_verification_email(email, username)
        return render_template("verify_notice.html", title="Verify Email", email=email, email_sent=email_sent)

    return render_template("register.html", title="Register")


@app.route("/verify/<token>")
def verify_email(token):
    try:
        email = read_verify_token(token)
    except SignatureExpired:
        flash("Verification link expired. Please request a new link.", "error")
        return redirect(url_for("resend_verification"))
    except BadSignature:
        flash("Invalid verification link.", "error")
        return redirect(url_for("login"))

    user = query_one("SELECT id, username, is_verified FROM users WHERE email = %s", (email,))
    if not user:
        flash("Account not found.", "error")
        return redirect(url_for("register"))

    if not user["is_verified"]:
        execute(
            "UPDATE users SET is_verified = 1, verified_at = NOW() WHERE email = %s",
            (email,),
        )

    flash("Account verified. You can login now.", "success")
    return redirect(url_for("login"))


@app.route("/resend-verification", methods=["GET", "POST"])
def resend_verification():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = query_one("SELECT username, is_verified FROM users WHERE email = %s", (email,))
        if not user:
            flash("No account was found with this email.", "error")
            return render_template("resend_verification.html", title="Resend Verification")
        if user["is_verified"]:
            flash("This account is already verified. Please login.", "success")
            return redirect(url_for("login"))

        email_sent = send_verification_email(email, user["username"])
        return render_template("verify_notice.html", title="Verify Email", email=email, email_sent=email_sent)

    return render_template("resend_verification.html", title="Resend Verification")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = query_one("SELECT * FROM users WHERE email = %s", (email,))
        if not user or not check_password_hash(user["password_hash"], password):
            flash("Incorrect email or password.", "error")
            return render_template("login.html", title="Login")

        if not user["is_verified"]:
            flash("Please verify your email before logging in.", "error")
            return redirect(url_for("resend_verification"))

        session.clear()
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        session["email"] = user["email"]
        flash("Welcome back.", "success")
        return redirect(url_for("dashboard"))

    return render_template("login.html", title="Login")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out.", "success")
    return redirect(url_for("home"))


@app.route("/api/f1-races")
def api_f1_races():
    year = request.args.get("year", str(datetime.utcnow().year))
    if not year.isdigit() or len(year) != 4:
        return jsonify({"error": "Year must be a 4-digit number."}), 400

    params = urlencode({"year": year})
    api_url = f"{app.config['OPENF1_BASE_URL']}/meetings?{params}"

    try:
        req = Request(api_url, headers={"User-Agent": "F1Design7Demo/1.0"})
        with urlopen(req, timeout=12) as response:
            raw = response.read().decode("utf-8")
            meetings = json.loads(raw)
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
        return jsonify({"error": "Could not load F1 race data.", "details": str(exc)}), 502

    cleaned = []
    for meeting in meetings:
        cleaned.append({
            "meeting_name": meeting.get("meeting_name"),
            "official_name": meeting.get("meeting_official_name"),
            "country_name": meeting.get("country_name"),
            "location": meeting.get("location"),
            "circuit_short_name": meeting.get("circuit_short_name"),
            "circuit_image": meeting.get("circuit_image"),
            "date_start": meeting.get("date_start"),
            "date_end": meeting.get("date_end"),
            "is_cancelled": meeting.get("is_cancelled"),
        })

    cleaned.sort(key=lambda item: item.get("date_start") or "")
    return jsonify({"year": year, "count": len(cleaned), "races": cleaned})


if __name__ == "__main__":
    app.run(debug=True)
