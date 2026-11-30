"""CÓDIGO VULNERABLE ORIGINAL (solo para laboratorio / evidencia).

No desplegar. Se conserva como referencia para el informe de vulnerabilidades
y para ejecutar el escaneo comparativo antes/después con OWASP ZAP.
"""
import os
import sqlite3

from flask import Flask, request, render_template_string

app = Flask(__name__)
app.secret_key = "super-secreto-123"          # VULN: secreto hardcodeado
DB = "/tmp/users_vuln.db"


def init_db():
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE IF NOT EXISTS users "
                "(id INTEGER PRIMARY KEY, user TEXT, pass TEXT)")
    con.execute("INSERT OR IGNORE INTO users (id,user,pass) "
                "VALUES (1,'admin','admin123')")   # VULN: clave en texto plano
    con.commit()
    con.close()


init_db()


@app.route("/")
def index():
    return "<h1>DevSecOps Demo App (VULNERABLE)</h1>"


@app.route("/hello")
def hello():
    name = request.args.get("name", "mundo")
    # VULN: XSS reflejado y SSTI (entrada del usuario sin escapar)
    return render_template_string("<h1>Hello, " + name + "!</h1>")


@app.route("/search")
def search():
    q = request.args.get("q", "")
    # VULN: XSS reflejado (concatenación directa en HTML)
    return "<h2>Resultados para: %s</h2>" % q


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = request.form.get("user", "")
        pwd = request.form.get("pass", "")
        con = sqlite3.connect(DB)
        # VULN: SQL Injection (consulta concatenada)
        query = "SELECT * FROM users WHERE user='%s' AND pass='%s'" % (user, pwd)
        row = con.execute(query).fetchone()
        con.close()
        return "Login OK" if row else "Credenciales invalidas"
    return '<form method="post"><input name="user"><input name="pass"><button>Entrar</button></form>'


@app.route("/ping")
def ping():
    host = request.args.get("host", "127.0.0.1")
    # VULN: Command Injection
    return os.popen("ping -c 1 " + host).read()


if __name__ == "__main__":
    # VULN: modo debug activo en produccion
    app.run(host="0.0.0.0", port=5001, debug=True)
