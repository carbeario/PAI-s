import sqlite3
from hashlib import sha256

DB_NAME = "banco.db"

def crear_base_datos():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL
    )
    """)
    conn.commit()
    conn.close()

def registrar_usuario(nombre, password):
    password_hash = sha256(password.encode()).hexdigest()
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    try:
        cursor.execute("INSERT INTO usuarios (nombre, password_hash) VALUES (?, ?)", 
                       (nombre, password_hash))
        conn.commit()
        print("Usuario registrado correctamente")
    except sqlite3.IntegrityError:
        print("El usuario ya existe")
    finally:
        conn.close()

def verificar_usuario(nombre, password):
    password_hash = sha256(password.encode()).hexdigest()
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM usuarios WHERE nombre=? AND password_hash=?", 
                   (nombre, password_hash))
    usuario = cursor.fetchone()
    conn.close()
    
    return usuario is not None
