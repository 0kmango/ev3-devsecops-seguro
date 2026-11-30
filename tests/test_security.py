"""Pruebas unitarias y de seguridad de la aplicación corregida."""
import app as secure_app


def test_hello_escapa_entrada():
    """La entrada se escapa: no se ejecuta HTML inyectado."""
    client = secure_app.app.test_client()
    response = client.get("/hello?name=<script>alert(1)</script>")
    body = response.get_data(as_text=True)
    assert "&lt;script&gt;" in body
    assert "<script>" not in body


def test_search_rechaza_entrada_maliciosa():
    """La búsqueda rechaza caracteres no permitidos (400)."""
    client = secure_app.app.test_client()
    response = client.get("/search?q=<script>")
    assert response.status_code == 400


def test_login_sql_injection_bloqueada():
    """La inyección SQL clásica no autentica al atacante."""
    client = secure_app.app.test_client()
    response = client.post("/login", data={
        "user": "admin' OR '1'='1",
        "pass": "cualquiera",
    })
    assert response.status_code == 401


def test_login_credenciales_correctas():
    """Las credenciales válidas autentican correctamente."""
    client = secure_app.app.test_client()
    response = client.post("/login", data={"user": "admin", "pass": "admin123"})
    assert response.status_code == 200
    assert b"Login OK" in response.data


def test_ping_rechaza_command_injection():
    """El endpoint de ping solo acepta IPv4 y bloquea ';'."""
    client = secure_app.app.test_client()
    response = client.get("/ping?host=127.0.0.1;id")
    assert response.status_code == 400


def test_password_hash_no_texto_plano():
    """La contraseña no se almacena en texto plano."""
    import sqlite3
    con = sqlite3.connect(secure_app.DB)
    row = con.execute("SELECT salt, pass_hash FROM users WHERE user='admin'").fetchone()
    con.close()
    assert row is not None and row[0] and row[1]
    assert "admin123" not in (row[0] + row[1])
