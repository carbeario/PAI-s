# server/database.py

import sqlite3
from datetime import datetime

DB_FILE = "banco.db"

def crear_tablas():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    # Tabla de usuarios
    c.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            intentos INTEGER DEFAULT 0,
            bloqueado_hasta TEXT DEFAULT NULL,
            created_at TEXT NOT NULL
        )
    """)

    # Tabla de cuentas
    c.execute("""
        CREATE TABLE IF NOT EXISTS cuentas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            account_number TEXT UNIQUE NOT NULL,
            FOREIGN KEY (user_id) REFERENCES usuarios (id)
        )
    """)

    # Tabla de transacciones
    c.execute("""
        CREATE TABLE IF NOT EXISTS transacciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            origen TEXT NOT NULL,
            destino TEXT NOT NULL,
            cantidad REAL NOT NULL,
            nonce TEXT,
            mac TEXT,
            mac_valid INTEGER,
            timestamp TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES usuarios (id)
        )
    """)

    conn.commit()
    conn.close()


def inicializar_con_datos():
    crear_tablas()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    usuarios_pre = [
        ("alice", "password123"),
        ("bob", "qwerty"),
        ("carol", "123456"),
    ]

    for username, password in usuarios_pre:
        try:
            c.execute(
                "INSERT INTO usuarios (username, password, created_at) VALUES (?, ?, ?)",
                (username, password, datetime.now().isoformat())
            )
            user_id = c.lastrowid
            # Crear cuenta asociada
            account_number = f"ES-{user_id:04d}-{username.upper()}"
            c.execute(
                "INSERT INTO cuentas (user_id, account_number) VALUES (?, ?)",
                (user_id, account_number)
            )
        except sqlite3.IntegrityError:
            pass

    conn.commit()
    conn.close()


def registrar_usuario(username, password):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        c.execute(
            "INSERT INTO usuarios (username, password, created_at) VALUES (?, ?, ?)",
            (username, password, datetime.now().isoformat())
        )
        user_id = c.lastrowid
        account_number = f"ES-{user_id:04d}-{username.upper()}"
        c.execute(
            "INSERT INTO cuentas (user_id, account_number) VALUES (?, ?)",
            (user_id, account_number)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def verificar_usuario(username, password):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT id, password FROM usuarios WHERE username = ?", (username,))
    row = c.fetchone()
    conn.close()
    if row and row[1] == password:
        return True, "OK"
    elif row:
        return False, "Credenciales incorrectas"
    else:
        return False, "Usuario no encontrado"


def registrar_transaccion(user, origen, destino, cantidad, nonce, mac, mac_valid):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    c.execute("SELECT id FROM usuarios WHERE username = ?", (user,))
    row = c.fetchone()
    if not row:
        conn.close()
        return False
    user_id = row[0]

    c.execute("""
        INSERT INTO transacciones (user_id, origen, destino, cantidad, nonce, mac, mac_valid, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (user_id, origen, destino, cantidad, nonce, mac, int(mac_valid), datetime.now().isoformat()))

    conn.commit()
    conn.close()
    return True


def obtener_transacciones(username):
    conn = sqlite3.connect(DB_FILE)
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
    return filas
