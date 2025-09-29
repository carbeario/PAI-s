
# server/database.py - implementación requerida por serversocket.py
import sqlite3
from datetime import datetime
from server import security

DB_FILE = "banco.db"

def conectar():
    return sqlite3.connect(DB_FILE, check_same_thread=False)

def crear_tablas():
    conn = conectar()
    c = conn.cursor()
    # usuarios: store username, pwd_hash (blob), salt (blob), creado timestamp
    c.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            pwd_hash BLOB NOT NULL,
            salt BLOB NOT NULL,
            creado TIMESTAMP NOT NULL
        )
    """)
    # transacciones: origin, dest, cantidad, nonce, mac, timestamp, user_id FK
    c.execute("""
        CREATE TABLE IF NOT EXISTS transacciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            origen TEXT NOT NULL,
            destino TEXT NOT NULL,
            cantidad REAL NOT NULL,
            nonce TEXT,
            mac BLOB,
            timestamp TIMESTAMP NOT NULL,
            FOREIGN KEY (user_id) REFERENCES usuarios(id)
        )
    """)
    conn.commit()
    conn.close()


def inicializar_con_datos():
    """
    Registro inicial:
    - Crear tablas si no existen.
    - Crear usuarios pre-registrados (si no existen ya).
    - Sin transacciones previas.
    """
    crear_tablas()
    # usuarios pre-registrados
    seed_users = [
        ("admin", "admin123"),
        ("user", "user123"),
        ("demo", "demo123"),
    ]
    for u, p in seed_users:
        try:
            registrar_usuario(u, p)
        except Exception:
            # Si ya existe, ignorar
            pass


def registrar_usuario(username: str, password: str) -> bool:
    conn = conectar()
    c = conn.cursor()
    # check exists
    c.execute("SELECT id FROM usuarios WHERE username = ?", (username,))
    if c.fetchone():
        conn.close()
        return False
    dk, salt = security.hash_password(password)
    try:
        c.execute("INSERT INTO usuarios (username, pwd_hash, salt, creado) VALUES (?, ?, ?, ?)",
                  (username, dk, salt, datetime.utcnow()))
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()

def verificar_usuario(username: str, password: str):
    conn = conectar()
    c = conn.cursor()
    c.execute("SELECT pwd_hash, salt FROM usuarios WHERE username = ?", (username,))
    r = c.fetchone()
    conn.close()
    if not r:
        return False, "Usuario no encontrado"
    stored_dk, salt = r
    ok = security.verify_password(password, stored_dk, salt)
    if ok:
        return True, ""
    else:
        return False, "Contraseña incorrecta"

def registrar_transaccion(username: str, origen: str, destino: str, cantidad: float, nonce: str, mac: bytes, key_size: int) -> bool:
    conn = conectar()
    c = conn.cursor()
    c.execute("SELECT id FROM usuarios WHERE username = ?", (username,))
    r = c.fetchone()
    if not r:
        conn.close()
        return False
    user_id = r[0]
    # evitar replay: si nonce ya existe para ese usuario, rechazar
    c.execute("SELECT id FROM transacciones WHERE user_id = ? AND nonce = ?", (user_id, nonce))
    if c.fetchone():
        conn.close()
        return False
    c.execute("INSERT INTO transacciones (user_id, origen, destino, cantidad, nonce, mac, timestamp) VALUES (?, ?, ?, ?, ?, ?, ?)",
              (user_id, origen, destino, cantidad, nonce, mac, datetime.utcnow()))
    conn.commit()
    conn.close()
    return True

def obtener_transacciones(username: str):
    conn = conectar()
    c = conn.cursor()
    c.execute("""
        SELECT origen, destino, cantidad, timestamp
        FROM transacciones t
        JOIN usuarios u ON t.user_id = u.id
        WHERE u.username = ?
        ORDER BY timestamp DESC
    """, (username,))
    filas = c.fetchall()
    conn.close()
    # format results as strings
    res = []
    for origen, destino, cantidad, ts in filas:
        res.append((str(origen), str(destino), str(cantidad), str(ts)))
    return res
