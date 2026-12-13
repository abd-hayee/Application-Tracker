import os
import sqlite3

from functools import wraps
from flask import Flask, render_template, g, request, redirect, session, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from extractor import extract_opportunity


app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY")


DATABASE = 'tracker.db'


def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
    return db


@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect("/login")

        return f(*args, **kwargs)
    return decorated_function


@app.route("/")
@login_required
def index():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")

        if not username:
            return render_template("register.html", error="Username not entered")

        if not password:
            return render_template("register.html", error="Password not entered")

        if not confirm_password:
            return render_template("register.html", error="Confirm password not entered")

        if password != confirm_password:
            return render_template("register.html", error="Passwords do not match")

        db = get_db()

        hashed_password = generate_password_hash(password)

        try:
            db.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)",
                       (username, hashed_password))
            db.commit()
        except sqlite3.IntegrityError:
            return render_template("register.html", error="Username already taken")

        return redirect("/login")
    else:
        return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():

    session.clear()

    if request.method == "POST":

        username = request.form.get("username")
        password = request.form.get("password")

        if not username:
            return render_template("login.html", error="Username not entered")

        elif not password:
            return render_template("login.html", error="Password not entered")

        db = get_db()

        rows = db.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        )

        row = rows.fetchone()

        if row is None or not check_password_hash(
            row["password_hash"], password
        ):
            return render_template("login.html", error="Invalid username or password entered")

        session["user_id"] = row["id"]

        return redirect("/")

    else:
        return render_template("login.html")


@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")


@app.route("/add", methods=["GET", "POST"])
@login_required
def add():
    if request.method == "POST":
        page_text = request.form.get("page_text")

        if not page_text:
            return render_template("add.html", error="Text not entered")

        try:
            result = extract_opportunity(page_text)
        except Exception as e:
            print(e)
            return render_template("add.html", error="Couldn't read that page. Please try again.")

        db = get_db()

        name = result.name
        deadline = result.deadline
        deadline_time_zone = result.deadline_time_zone

        cursor = db.execute("INSERT INTO opportunities (user_id, name, deadline, deadline_time_zone, application_text) VALUES (?, ?, ?, ?, ?)",
                            (session["user_id"], name, deadline, deadline_time_zone, page_text))

        opportunity_id = cursor.lastrowid

        for todo in result.todos:
            db.execute("INSERT INTO todos (opportunity_id, name, own_deadline, deadline_time_zone) VALUES (?, ?, ?, ?)",
                       (opportunity_id, todo.name, todo.own_deadline, todo.deadline_time_zone))

        db.commit()

        return redirect("/")
    else:
        return render_template("add.html")
