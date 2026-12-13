import os
import sqlite3

from flask import Flask, render_template, g, request, redirect
from werkzeug.security import generate_password_hash, check_password_hash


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


@app.route("/")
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
            db.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", (username, hashed_password))
            db.commit()
        except sqlite3.IntegrityError:
            return render_template("register.html", error="Username already taken")

        return redirect("/login")
    else:
        return render_template("register.html")
