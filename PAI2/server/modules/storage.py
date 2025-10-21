# storage.py
import sqlite3
from pathlib import Path
# --- NUEVA IMPORTACIÓN ---
from .utils import hash_password, generate_salt

# --- Crear carpeta data si no existe ---
ROOT_DIR = Path(__file__).parent.parent.resolve()
DB_DIR = ROOT_DIR / "data"
DB_DIR.mkdir(parents=True, exist_ok=True)

DB_USERS = DB_DIR / "users.sqlite"
DB_MESSAGES = DB_DIR / "messages.sqlite"
DB_TIMEOUT = 10 # segundos

def init_db():
    """Crea tablas si no existen y añade usuarios iniciales."""
    # Usuarios
    conn = sqlite3.connect(DB_USERS, timeout=DB_TIMEOUT)
    c = conn.cursor()
    # --- MODIFICACIÓN: Añadida la columna message_count ---
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            failed_attempts INTEGER DEFAULT 0,
            lock_until REAL DEFAULT 0,
            message_count INTEGER DEFAULT 0 NOT NULL 
        )
    ''')
    # --- FIN MODIFICACIÓN ---
    
    # --- NUEVO BLOQUE: Añadir usuarios preexistentes ---
    c.execute("SELECT COUNT(id) FROM users")
    if c.fetchone()[0] == 0:
        print("Base de datos de usuarios vacía. Creando usuarios iniciales...")
        initial_users = [
            ("admin", "AdminPass123!"),
            ("employee1", "EmpPass123"),
            ("employee2", "EmpPass456")
        ]
        # El INSERT no necesita cambios, ya que 'message_count' usa DEFAULT 0
        for user, pw in initial_users:
            salt = generate_salt()
            pw_hash = hash_password(pw, salt)
            c.execute("INSERT INTO users (username, password_hash, salt) VALUES (?, ?, ?)",
                      (user, pw_hash, salt))
        print(f"{len(initial_users)} usuarios iniciales creados.")
    # --- FIN NUEVO BLOQUE ---

    conn.commit()
    conn.close()

    # Mensajes (sin cambios)
    conn = sqlite3.connect(DB_MESSAGES, timeout=DB_TIMEOUT)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user TEXT NOT NULL,
            text TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

def add_user(username: str, password_hash: str, salt: str):
    conn = sqlite3.connect(DB_USERS, timeout=DB_TIMEOUT)
    c = conn.cursor()
    # Este INSERT funciona bien, 'message_count' se pondrá a 0 por defecto
    c.execute("INSERT INTO users (username, password_hash, salt) VALUES (?, ?, ?)",
              (username, password_hash, salt))
    conn.commit()
    conn.close()

def get_user(username: str):
    conn = sqlite3.connect(DB_USERS, timeout=DB_TIMEOUT)
    # Devolver filas como objetos que permiten acceso por nombre de columna
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=?", (username,))
    user = c.fetchone()
    conn.close()
    return user

def update_failed_attempts(username: str, attempts: int, lock_until: float):
    conn = sqlite3.connect(DB_USERS, timeout=DB_TIMEOUT)
    c = conn.cursor()
    c.execute("UPDATE users SET failed_attempts=?, lock_until=? WHERE username=?",
              (attempts, lock_until, username))
    conn.commit()
    conn.close()

# --- MODIFICACIÓN: La función ahora hace dos operaciones ---
def add_message(username: str, text: str, timestamp: str):
    
    # 1. Insertar el mensaje en la base de datos de mensajes
    conn_msg = sqlite3.connect(DB_MESSAGES, timeout=DB_TIMEOUT)
    c_msg = conn_msg.cursor()
    c_msg.execute("INSERT INTO messages (user, text, timestamp) VALUES (?, ?, ?)",
              (username, text, timestamp))
    conn_msg.commit()
    conn_msg.close()
    
    # 2. Incrementar el contador en la base de datos de usuarios
    conn_user = sqlite3.connect(DB_USERS, timeout=DB_TIMEOUT)
    c_user = conn_user.cursor()
    c_user.execute("UPDATE users SET message_count = message_count + 1 WHERE username = ?",
                   (username,))
    conn_user.commit()
    conn_user.close()
# --- FIN MODIFICACIÓN ---