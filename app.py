
from flask import Flask, render_template, request, redirect, url_for, session, flash
from functools import wraps
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "reddrop_secret_key_2026"


# DATABASE CONNECTION
def get_db():
    conn = sqlite3.connect("reddrop.db")
    conn.row_factory = sqlite3.Row
    return conn


# CREATE DATABASE TABLES
def create_table():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS donors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            age INTEGER NOT NULL,
            gender TEXT NOT NULL,
            blood_group TEXT NOT NULL,
            phone TEXT NOT NULL,
            city TEXT NOT NULL,
            address TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    conn.commit()
    conn.close()


create_table()


# LOGIN REQUIRED DECORATOR
def login_required(route_function):
    @wraps(route_function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login first to continue.")
            return redirect(url_for("login"))

        return route_function(*args, **kwargs)

    return wrapper


# HOME PAGE
@app.route("/")
def home():
    return render_template("index.html")


# ABOUT PAGE
@app.route("/about")
def about():
    return render_template("about.html")


# SIGNUP PAGE
@app.route("/signup", methods=["GET", "POST"])
def signup():

    if request.method == "POST":

        name = request.form["name"].strip()
        email = request.form["email"].lower().strip()
        password = request.form["password"]

        if not name:
            flash("Please enter your name.")
            return redirect(url_for("signup"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for("signup"))

        hashed_password = generate_password_hash(password)

        conn = get_db()

        try:
            conn.execute("""
                INSERT INTO users (name, email, password)
                VALUES (?, ?, ?)
            """, (name, email, hashed_password))

            conn.commit()

            flash("Account created successfully! Please login.")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            flash("Email already registered.")

        finally:
            conn.close()

    return render_template("signup.html")


# LOGIN PAGE
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"].lower().strip()
        password = request.form["password"]

        conn = get_db()

        user = conn.execute("""
            SELECT * FROM users WHERE email = ?
        """, (email,)).fetchone()

        conn.close()

        if user and check_password_hash(user["password"], password):

            session["user_id"] = user["id"]
            session["user_name"] = user["name"]

            flash("Login successful!")

            return redirect(url_for("dashboard"))

        flash("Invalid email or password.")

    return render_template("login.html")


# DASHBOARD PAGE
@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")


# LOGOUT
@app.route("/logout", methods=["POST"])
@login_required
def logout():

    session.clear()

    flash("You have logged out successfully.")

    return redirect(url_for("home"))


# REGISTER DONOR
@app.route("/register-donor", methods=["GET", "POST"])
@login_required
def register_donor():

    if request.method == "POST":

        name = request.form["name"].strip()
        age = request.form["age"]
        gender = request.form["gender"]
        blood_group = request.form["blood_group"]
        phone = request.form["phone"].strip()
        city = request.form["city"].strip()
        address = request.form["address"].strip()

        if not name or not city or not address:
            flash("Please fill all required details.")
            return redirect(url_for("register_donor"))

        if not age.isdigit() or not 18 <= int(age) <= 65:
            flash("Age must be between 18 and 65.")
            return redirect(url_for("register_donor"))

        if not phone.isdigit() or len(phone) != 10:
            flash("Enter a valid 10-digit mobile number.")
            return redirect(url_for("register_donor"))

        valid_groups = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]

        if blood_group not in valid_groups:
            flash("Please select a valid blood group.")
            return redirect(url_for("register_donor"))

        if gender not in ["Male", "Female", "Other"]:
            flash("Please select a valid gender.")
            return redirect(url_for("register_donor"))

        conn = get_db()

        conn.execute("""
            INSERT INTO donors
            (user_id, name, age, gender, blood_group, phone, city, address)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            session["user_id"],
            name,
            int(age),
            gender,
            blood_group,
            phone,
            city,
            address
        ))

        conn.commit()
        conn.close()

        flash("Donor registered successfully!")

        return redirect(url_for("donors"))

    return render_template("register_donor.html")


# FIND DONORS
@app.route("/donors")
@login_required
def donors():

    blood_group = request.args.get("blood_group", "").strip()
    city = request.args.get("city", "").strip()

    conn = get_db()

    query = "SELECT * FROM donors WHERE 1=1"
    values = []

    if blood_group:
        query += " AND blood_group = ?"
        values.append(blood_group)

    if city:
        query += " AND city LIKE ?"
        values.append("%" + city + "%")

    query += " ORDER BY id DESC"

    donor_list = conn.execute(query, values).fetchall()

    conn.close()

    return render_template(
        "donors.html",
        donors=donor_list,
        selected_blood_group=blood_group,
        selected_city=city
    )


# DONOR DETAILS
@app.route("/donor/<int:donor_id>")
@login_required
def donor_detail(donor_id):

    conn = get_db()

    donor = conn.execute("""
        SELECT * FROM donors WHERE id = ?
    """, (donor_id,)).fetchone()

    conn.close()

    if donor is None:
        return "Donor not found", 404

    return render_template("donor_detail.html", donor=donor)


# MY PROFILE
@app.route("/my-profile")
@login_required
def my_profile():

    conn = get_db()

    user = conn.execute("""
        SELECT id, name, email
        FROM users
        WHERE id = ?
    """, (session["user_id"],)).fetchone()

    conn.close()

    if user is None:
        session.clear()
        flash("Please login again.")
        return redirect(url_for("login"))

    return render_template("my_profile.html", user=user)


# RUN APPLICATION
if __name__ == "__main__":
    app.run(debug=True)
