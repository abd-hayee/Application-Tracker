# AI assistance: I used Claude (Anthropic) as a tutor while building this project.
# It explained concepts, syntax and error messages, reviewed code I wrote and
# pointed out bugs, and discussed design decisions with me. The code is my own;
# where Claude gave short syntax examples, I adapted them.
# The register and login routes are adapted from my CS50 Finance solution, and
# login_required from Flask's documentation, as used in CS50 Finance.
# The get_db/close_connection pattern follows Flask's "Using SQLite 3 with Flask" docs.


import os
import sqlite3

from functools import wraps
from flask import Flask, render_template, g, request, redirect, session, url_for, abort
from werkzeug.security import generate_password_hash, check_password_hash
from extractor import extract_opportunity
from helpers import days_left, deadline_label


app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY")


DATABASE = 'tracker.db'


app.jinja_env.globals["days_left"] = days_left
app.jinja_env.globals["deadline_label"] = deadline_label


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


def get_owned_todo(todo_id):
    db = get_db()

    todo = db.execute("SELECT todos.opportunity_id FROM todos JOIN opportunities ON todos.opportunity_id = opportunities.id WHERE todos.id = ? AND opportunities.user_id = ?",
                      (todo_id, session["user_id"])).fetchone()

    if todo is None:
        abort(404)

    return todo


def get_owned_opportunity(opportunity_id):
    db = get_db()

    opportunity = db.execute("SELECT id, name, deadline, deadline_time_zone FROM opportunities WHERE id = ? AND user_id = ?",
                             (opportunity_id, session["user_id"],)).fetchone()

    if opportunity is None:
        abort(404)

    return opportunity


@app.route("/")
@login_required
def index():
    db = get_db()

    opportunities = db.execute("""
        SELECT opportunities.id, opportunities.name, opportunities.deadline, opportunities.deadline_time_zone, COUNT(todos.id) AS total, COALESCE(SUM(todos.done), 0) AS done_count
        FROM opportunities
        LEFT JOIN todos ON todos.opportunity_id = opportunities.id
        WHERE opportunities.user_id = ?
        GROUP BY opportunities.id
        ORDER BY opportunities.deadline NULLS LAST""",
        (session["user_id"],)).fetchall()

    return render_template("index.html", opportunities=opportunities)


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


@app.route("/opportunity/<int:opportunity_id>")
@login_required
def view_opportunity(opportunity_id):
    db = get_db()

    opportunity = get_owned_opportunity(opportunity_id)

    todos = db.execute("SELECT id, name, own_deadline, deadline_time_zone, done FROM todos WHERE opportunity_id = ?",
                       (opportunity_id,)).fetchall()

    done_count = sum(todo["done"] for todo in todos)

    total = len(todos)

    if total == 0:
        percentage = 0
    else:
        percentage = round((done_count / total) * 100)

    return render_template("opportunity.html",
                           opportunity=opportunity,
                           todos=todos,
                           done_count=done_count,
                           total=total,
                           percentage=percentage)


@app.route("/todo/<int:todo_id>/toggle", methods=["POST"])
@login_required
def toggle_todo(todo_id):
    db = get_db()

    todo = get_owned_todo(todo_id)

    db.execute("UPDATE todos SET done = 1 - done WHERE id = ?", (todo_id,))

    db.commit()

    return redirect(f"/opportunity/{todo['opportunity_id']}")


@app.route("/todo/<int:todo_id>/delete", methods=["POST"])
@login_required
def delete_todo(todo_id):
    db = get_db()

    todo = get_owned_todo(todo_id)

    db.execute("DELETE FROM todos WHERE id = ?", (todo_id,))

    db.commit()

    return redirect(f"/opportunity/{todo['opportunity_id']}")


@app.route("/opportunity/<int:opportunity_id>/todos", methods=["POST"])
@login_required
def add_todo(opportunity_id):
    get_owned_opportunity(opportunity_id)

    name = request.form.get("add_todo")

    if not name:
        return redirect(f"/opportunity/{opportunity_id}")

    db = get_db()

    db.execute("INSERT INTO todos (opportunity_id, name) VALUES (?, ?)", (opportunity_id, name,))

    db.commit()

    return redirect(f"/opportunity/{opportunity_id}")


@app.route("/opportunity/<int:opportunity_id>/delete", methods=["POST"])
@login_required
def delete_opportunity(opportunity_id):
    db = get_db()

    get_owned_opportunity(opportunity_id)

    db.execute("DELETE FROM opportunities WHERE id = ?", (opportunity_id,))

    db.commit()

    return redirect("/")


@app.route("/opportunity/<int:opportunity_id>/source", methods=["GET"])
@login_required
def view_original_text(opportunity_id):
    db = get_db()

    application = db.execute("SELECT name, application_text FROM opportunities WHERE id = ? AND user_id = ?",
                            (opportunity_id, session["user_id"],)).fetchone()

    if application is None:
        abort(404)

    return render_template("source.html",
                           opportunity_id=opportunity_id,
                           name=application["name"],
                           text=application["application_text"])
