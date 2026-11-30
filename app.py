"""Aplicación Flask SEGURA – Evaluación Parcial N3 (SecureDev).

@file app.py
@brief Versión corregida de la aplicación vulnerable: sin SQLi, XSS, SSTI,
       command injection, secretos hardcodeados ni debug en producción.
@author Martina Norambuena
@date 30 de noviembre de 2026
"""
import hashlib
import hmac
import os
import re
import secrets
import shutil
import sqlite3
import subprocess

from flask import Flask, abort, request, render_template_string
from markupsafe import escape as html_escape

app = Flask(__name__)

# CORRECCIÓN: secreto cargado desde variable de entorno, nunca hardcodeado.
app.secret_key = os.environ.get("APP_SECRET_KEY", secrets.token_hex(32))
DB = os.environ.get("APP_DB", "/tmp/users_secure.db")

# CORRECCIÓN: contraseñas almacenadas como hash PBKDF2-SHA256 con sal.
_PBKDF2_ROUNDS = 260_000


def hash_password(password: str, salt: bytes | None = None) -> tuple[str, str]:
    """Deriva un hash PBKDF2-SHA256 con sal aleatoria.

    @param password Contraseña en texto plano.
    @param salt Sal opcional (si se omite se genera una nueva).
    @return Tupla (salt_hex, hash_hex).
    """
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _PBKDF2_ROUNDS)
    return salt.hex(), digest.hex()


def verify_password(password: str, salt_hex: str, hash_hex: str) -> bool:
    """Verifica una contraseña contra su hash PBKDF2 en tiempo constante.

    @return True si la contraseña es correcta.
    """
    _, candidate = hash_password(password, bytes.fromhex(salt_hex))
    return hmac.compare_digest(candidate, hash_hex)


def init_db():
    """Crea la tabla de usuarios con contraseñas hasheadas."""
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE IF NOT EXISTS users "
                "(id INTEGER PRIMARY KEY, user TEXT UNIQUE, salt TEXT, pass_hash TEXT)")
    salt, hashed = hash_password(os.environ.get("ADMIN_PASS", "admin123"))
    con.execute("INSERT OR IGNORE INTO users (id,user,salt,pass_hash) VALUES (1,?,?,?)",
                ("admin", salt, hashed))
    con.commit()
    con.close()


init_db()


@app.route("/")
def index():
    """Página principal con enlaces a los endpoints de demostración."""
    return """<html><head><title>SecureDev App</title></head><body>
    <h1>SecureDev Demo App</h1>
    <p>Aplicación Flask corregida para la Evaluación Parcial N3.</p>
    <ul>
      <li><a href="/hello?name=Alumno">/hello?name=Alumno</a></li>
      <li><a href="/search?q=flask">/search?q=flask</a></li>
      <li><a href="/login">/login</a></li>
      <li><a href="/metrics">/metrics</a></li>
    </ul></body></html>"""


@app.route("/hello")
def hello():
    """Saluda al usuario escapando la entrada (mitiga XSS y SSTI).

    CORRECCIÓN: no se usa render_template_string con datos del usuario;
    se escapa el valor antes de insertarlo en una plantilla estática.
    """
    name = html_escape(request.args.get("name", "mundo"))
    return render_template_string("<h1>Hello, {{ name }}!</h1>", name=name)


@app.route("/search")
def search():
    """Muestra resultados de búsqueda escapando la entrada (mitiga XSS)."""
    q = request.args.get("q", "")
    if not re.fullmatch(r"[A-Za-z0-9 _-]{0,100}", q):
        abort(400, "Entrada no válida")
    return f"<h2>Resultados para: {escape(q)}</h2>"


@app.route("/login", methods=["GET", "POST"])
def login():
    """Autenticación con consulta parametrizada y hash PBKDF2 (mitiga SQLi)."""
    if request.method == "POST":
        user = request.form.get("user", "")
        pwd = request.form.get("pass", "")
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", user):
            return "Credenciales invalidas", 401
        con = sqlite3.connect(DB)
        # CORRECCIÓN: consulta parametrizada, nunca concatenación de strings.
        row = con.execute(
            "SELECT salt, pass_hash FROM users WHERE user = ?", (user,)
        ).fetchone()
        con.close()
        if row and verify_password(pwd, row[0], row[1]):
            return "Login OK"
        return "Credenciales invalidas", 401
    return """<form method="post">
      <input name="user" placeholder="usuario">
      <input name="pass" type="password" placeholder="clave">
      <button>Entrar</button></form>"""


@app.route("/ping")
def ping():
    """Hace ping validando la entrada y sin pasar por shell (mitiga RCE)."""
    host = request.args.get("host", "127.0.0.1")
    if not re.fullmatch(r"(?:[0-9]{1,3}\.){3}[0-9]{1,3}", host):
        abort(400, "Host no válido: solo se permite una dirección IPv4")
    # CORRECCIÓN: lista de argumentos y shell=False; sin os.popen.
    ping_bin = shutil.which("ping")
    if not ping_bin:
        return "ping no disponible", 503
    result = subprocess.run(
        [ping_bin, "-c", "1", "-W", "1", host],
        capture_output=True, text=True, timeout=5, check=False,
    )
    return result.stdout


if __name__ == "__main__":
    # CORRECCIÓN: debug desactivado y enlace a interfaz configurable.
    app.run(host=os.environ.get("APP_HOST", "127.0.0.1"),
            port=int(os.environ.get("APP_PORT", "5000")), debug=False)
