from flask import Flask, render_template_string, request, redirect, session
import sqlite3
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = "super_secret_key"

DATABASE = "database.db"

# ------------------ BASE DE DATOS ------------------

def init_db():
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            rol TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS partes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario TEXT,
            proyecto TEXT,
            horas REAL,
            horas_extra REAL,
            km REAL,
            dietas REAL,
            fecha TEXT
        )
    """)

    conn.commit()
    conn.close()

init_db()

# ------------------ CREAR ADMIN POR DEFECTO ------------------

def crear_admin():
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("SELECT * FROM usuarios WHERE username='admin'")
    if not c.fetchone():
        c.execute("INSERT INTO usuarios (username, password, rol) VALUES (?, ?, ?)",
                  ("admin", "admin123", "admin"))
        conn.commit()
    conn.close()

crear_admin()

# ------------------ LOGIN ------------------

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect(DATABASE)
        c = conn.cursor()
        c.execute("SELECT rol FROM usuarios WHERE username=? AND password=?", (username, password))
        user = c.fetchone()
        conn.close()

        if user:
            session["user"] = username
            session["rol"] = user[0]
            return redirect("/dashboard")

    return """
    <h2>Login</h2>
    <form method="POST">
        Usuario: <input name="username"><br>
        Contraseña: <input name="password" type="password"><br>
        <button>Entrar</button>
    </form>
    """

# ------------------ DASHBOARD ------------------

@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if "user" not in session:
        return redirect("/")

    if request.method == "POST":
        proyecto = request.form["proyecto"]
        horas = float(request.form["horas"])
        horas_extra = float(request.form["horas_extra"])
        km = float(request.form["km"])
        dietas = float(request.form["dietas"])

        conn = sqlite3.connect(DATABASE)
        c = conn.cursor()
        c.execute("""
            INSERT INTO partes (usuario, proyecto, horas, horas_extra, km, dietas, fecha)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (session["user"], proyecto, horas, horas_extra, km, dietas, datetime.now()))
        conn.commit()
        conn.close()

        return redirect("/dashboard")

    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()

    if session["rol"] == "admin":
        c.execute("SELECT * FROM partes")
    else:
        c.execute("SELECT * FROM partes WHERE usuario=?", (session["user"],))

    partes = c.fetchall()
    conn.close()

    total = 0
    for p in partes:
        total += p[3]*25 + p[4]*30 + p[5]*0.42 + p[6]

    return render_template_string("""
    <h2>Bienvenido {{user}} ({{rol}})</h2>
    <a href="/logout">Cerrar sesión</a>

    <h3>Nuevo Parte</h3>
    <form method="POST">
        Proyecto: <input name="proyecto"><br>
        Horas normales: <input name="horas" value="0"><br>
        Horas extra: <input name="horas_extra" value="0"><br>
        Km: <input name="km" value="0"><br>
        Dietas (€): <input name="dietas" value="0"><br>
        <button>Guardar</button>
    </form>

    <h3>Partes registrados</h3>
    <table border="1">
    <tr>
        <th>Usuario</th><th>Proyecto</th><th>Horas</th>
        <th>Horas Extra</th><th>Km</th><th>Dietas</th>
    </tr>
    {% for p in partes %}
    <tr>
        <td>{{p[1]}}</td>
        <td>{{p[2]}}</td>
        <td>{{p[3]}}</td>
        <td>{{p[4]}}</td>
        <td>{{p[5]}}</td>
        <td>{{p[6]}}</td>
    </tr>
    {% endfor %}
    </table>

    <h3>Total Proyecto: {{total}} €</h3>
    """, user=session["user"], rol=session["rol"], partes=partes, total=total)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run()