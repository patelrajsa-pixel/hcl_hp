from flask import Flask, render_template, request, redirect, session
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "secret"

UPLOAD_TEAM = "static/uploads/teams"
UPLOAD_PLAYER = "static/uploads/players"

os.makedirs(UPLOAD_TEAM, exist_ok=True)
os.makedirs(UPLOAD_PLAYER, exist_ok=True)


# ---------------- DATABASE ----------------
def db():
    return sqlite3.connect("database.db")


def create_tables():
    con = db()

    con.execute("""
    CREATE TABLE IF NOT EXISTS teams(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        logo TEXT,
        played INTEGER DEFAULT 0,
        won INTEGER DEFAULT 0,
        lost INTEGER DEFAULT 0,
        points INTEGER DEFAULT 0
    )
    """)

    con.execute("""
    CREATE TABLE IF NOT EXISTS players(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        team TEXT,
        photo TEXT,
        runs INTEGER DEFAULT 0
    )
    """)

    con.execute("""
    CREATE TABLE IF NOT EXISTS matches(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        team1 TEXT,
        team2 TEXT,
        date TEXT,
        score1 TEXT,
        score2 TEXT,
        winner TEXT
    )
    """)

    con.commit()


create_tables()


# ---------------- HOME ----------------
@app.route("/")
def home():
    return render_template("home.html")


# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form["username"] == "admin" and request.form["password"] == "1234":
            session["admin"] = True
            return redirect("/")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.pop("admin", None)
    return redirect("/")


# ---------------- ADD TEAM ----------------
@app.route("/add_team", methods=["GET", "POST"])
def add_team():
    if "admin" not in session:
        return redirect("/login")

    if request.method == "POST":
        name = request.form["name"]
        logo = request.files["logo"]

        path = ""
        if logo:
            path = f"{UPLOAD_TEAM}/{logo.filename}"
            logo.save(path)

        con = db()
        con.execute("INSERT INTO teams(name,logo) VALUES(?,?)", (name, path))
        con.commit()

        return redirect("/points")

    return render_template("add_team.html")


# ---------------- ADD PLAYER ----------------
@app.route("/add_player", methods=["GET", "POST"])
def add_player():
    if "admin" not in session:
        return redirect("/login")

    con = db()
    teams = con.execute("SELECT name FROM teams").fetchall()

    if request.method == "POST":
        name = request.form["name"]
        team = request.form["team"]
        photo = request.files["photo"]

        path = ""
        if photo:
            path = f"{UPLOAD_PLAYER}/{photo.filename}"
            photo.save(path)

        con.execute("INSERT INTO players(name,team,photo) VALUES(?,?,?)",
                    (name, team, path))
        con.commit()

        return redirect("/orange_cap")

    return render_template("add_player.html", teams=teams)


# ---------------- ADD MATCH ----------------
@app.route("/add_match", methods=["GET", "POST"])
def add_match():
    con = db()
    teams = con.execute("SELECT name FROM teams").fetchall()

    if request.method == "POST":
        con.execute(
            "INSERT INTO matches(team1,team2,date) VALUES(?,?,?)",
            (request.form["team1"],
             request.form["team2"],
             request.form["date"])
        )
        con.commit()
        return redirect("/matches")

    return render_template("add_match.html", teams=teams)


# ---------------- MATCHES ----------------
@app.route("/matches")
def matches():
    con = db()
    data = con.execute("SELECT * FROM matches").fetchall()
    return render_template("matches.html", matches=data)


# ---------------- ADD SCORE + AUTO POINTS ----------------
@app.route("/add_score", methods=["GET", "POST"])
def add_score():
    con = db()
    matches = con.execute("SELECT * FROM matches").fetchall()

    if request.method == "POST":
        mid = request.form["match_id"]
        winner = request.form["winner"]
        runs_player = request.form["player"]
        runs = int(request.form["runs"])

        con.execute("UPDATE matches SET winner=? WHERE id=?", (winner, mid))

        con.execute("""
        UPDATE teams
        SET played=played+1,
            won=won+1,
            points=points+2
        WHERE name=?
        """, (winner,))

        con.execute("""
        UPDATE players
        SET runs=runs+?
        WHERE name=?
        """, (runs, runs_player))

        con.commit()

        return redirect("/results")

    return render_template("add_score.html", matches=matches)


# ---------------- RESULTS ----------------
@app.route("/results")
def results():
    con = db()
    data = con.execute("SELECT * FROM matches").fetchall()
    return render_template("results.html", results=data)


# ---------------- POINTS TABLE ----------------
@app.route("/points")
def points():
    con = db()
    table = con.execute("SELECT * FROM teams ORDER BY points DESC").fetchall()
    return render_template("points.html", table=table)


# ---------------- ORANGE CAP ----------------
@app.route("/orange_cap")
def orange_cap():
    con = db()
    players = con.execute("SELECT * FROM players ORDER BY runs DESC").fetchall()
    return render_template("orange_cap.html", players=players)


# ---------------- RUN ----------------
if __name__ == "__main__":
    create_tables()
    app.run(debug=True,port=5001)