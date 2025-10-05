# server/database.py - versión mejorada con validación HMAC, sesiones persistentes y logging
import sqlite3
from datetime import datetime
from typing import Optional, Dict, Tuple, Any
from server import security
from tests.utils.attack_logger import log_attack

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
    # sesiones: session_id, user_id, session_key (blob), created, last_activity
    c.execute("""
        CREATE TABLE IF NOT EXISTS sesiones (
            session_id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            session_key BLOB NOT NULL,
            created TIMESTAMP NOT NULL,
            last_activity TIMESTAMP NOT NULL,
            FOREIGN KEY (user_id) REFERENCES usuarios(id)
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
    # índices útiles
    c.execute("CREATE INDEX IF NOT EXISTS idx_trans_user ON transacciones(user_id)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_trans_nonce_user ON transacciones(user_id, nonce)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_ses_user ON sesiones(user_id)")
    conn.commit()
    conn.close()

def inicializar_con_datos():
    """
    Crear estructura y seed de usuarios.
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

# ---------------------------
# Usuarios: registrar / verificar
# ---------------------------
def registrar_usuario(username: str, password: str) -> bool:
    """
    Crea un usuario con hash PBKDF2 + salt.
    Devuelve True si se creó, False si ya existe o error.
    """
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

def get_user_id(username: str) -> Optional[int]:
    conn = conectar()
    c = conn.cursor()
    c.execute("SELECT id FROM usuarios WHERE username = ?", (username,))
    r = c.fetchone()
    conn.close()
    if not r:
        return None
    return r[0]

def verificar_usuario(username: str, password: str) -> Tuple[bool, str]:
    """
    Verifica credenciales. Devuelve (True, "") o (False, "reason").
    """
    conn = conectar()
    c = conn.cursor()
    c.execute("SELECT pwd_hash, salt FROM usuarios WHERE username = ?", (username,))
    r = c.fetchone()
    conn.close()
    if not r:
        # registrar intento fallido en logger
        log_attack("auth", "login_failed", False,
                   details="Usuario no encontrado",
                   extra={"username": username}, source="database")
        return False, "Usuario no encontrado"
    stored_dk, salt = r
    ok = security.verify_password(password, stored_dk, salt)
    if ok:
        return True, ""
    else:
        log_attack("auth", "login_failed", False,
                   details="Contraseña incorrecta",
                   extra={"username": username}, source="database")
        return False, "Contraseña incorrecta"

# ---------------------------
# Sesiones persistentes en DB
# ---------------------------
def crear_sesion(session_id: str, username: str, session_key: bytes) -> Tuple[bool, str]:
    """
    Crea una sesión persistente en DB. Devuelve (True, "") o (False, "reason").
    """
    user_id = get_user_id(username)
    if user_id is None:
        return False, "usuario_no_encontrado"
    conn = conectar()
    c = conn.cursor()
    now = datetime.utcnow()
    try:
        c.execute("INSERT INTO sesiones (session_id, user_id, session_key, created, last_activity) VALUES (?, ?, ?, ?, ?)",
                  (session_id, user_id, session_key, now, now))
        conn.commit()
        return True, ""
    except Exception as e:
        # posible collision de session_id o error
        return False, str(e)
    finally:
        conn.close()

def obtener_sesion(session_id: str) -> Optional[Dict[str, Any]]:
    """
    Devuelve dict con keys: session_id, user_id, username, session_key (bytes), created, last_activity
    o None si no existe.
    """
    conn = conectar()
    c = conn.cursor()
    c.execute("""
        SELECT s.session_id, s.user_id, u.username, s.session_key, s.created, s.last_activity
        FROM sesiones s JOIN usuarios u ON s.user_id = u.id
        WHERE s.session_id = ?
    """, (session_id,))
    r = c.fetchone()
    conn.close()
    if not r:
        return None
    session_id, user_id, username, session_key, created, last_activity = r
    return {
        "session_id": session_id,
        "user_id": user_id,
        "username": username,
        "session_key": session_key,
        "created": created,
        "last_activity": last_activity
    }

def invalidar_sesion(session_id: str) -> bool:
    conn = conectar()
    c = conn.cursor()
    c.execute("DELETE FROM sesiones WHERE session_id = ?", (session_id,))
    changed = c.rowcount
    conn.commit()
    conn.close()
    return changed > 0

# ---------------------------
# Transacciones con verificación HMAC y replay protection
# ---------------------------
def registrar_transaccion(username: str, origen: str, destino: str, cantidad: float, nonce: Optional[str], mac: Optional[bytes], timestamp: Optional[float], session_id: Optional[str]=None) -> Tuple[bool, str]:
    """
    Registra una transacción validando integridad cuando sea posible.
    - Si session_id y mac se pasan, intentará validar HMAC y binding de sesión.
    - Evita replay comprobando nonce único por usuario.
    Devuelve (True, "") en éxito, o (False, "reason") si algo falla.
    """
    conn = conectar()
    c = conn.cursor()
    # Obtener user id
    c.execute("SELECT id FROM usuarios WHERE username = ?", (username,))
    r = c.fetchone()
    if not r:
        conn.close()
        log_attack("database", "register_tx_user_missing", False,
                   details="Usuario no encontrado al intentar registrar transacción",
                   extra={"username": username, "origen": origen, "destino": destino}, source="database")
        return False, "usuario_no_encontrado"
    user_id = r[0]

    # Si session_id fue provisto, verificar binding de sesión y HMAC
    if session_id:
        ses = obtener_sesion(session_id)
        if not ses:
            conn.close()
            log_attack("test_mitm_attack", "mitm_relay_session_mismatch", True,
                       details="session_unknown al intentar transaccion", extra={"session_id": session_id, "username": username}, source="database")
            return False, "session_unknown"
        if ses["user_id"] != user_id:
            conn.close()
            log_attack("test_mitm_attack", "mitm_relay_session_mismatch", True,
                       details="session binding mismatch (session pertenece a otro usuario)",
                       extra={"session_id": session_id, "session_user_id": ses["user_id"], "claimed_user_id": user_id}, source="database")
            return False, "session_user_mismatch"
        # Validar timestamp y nonce presencia
        if timestamp is None or nonce is None or mac is None:
            conn.close()
            log_attack("database", "register_tx_missing_fields", False,
                       details="Campos timestamp/nonce/mac faltantes para transacción firmada", extra={"username": username}, source="database")
            return False, "missing_fields"
        # Comprueba nonce replay a nivel base datos
        c.execute("SELECT id FROM transacciones WHERE user_id = ? AND nonce = ?", (user_id, nonce))
        if c.fetchone():
            conn.close()
            log_attack("test_replay_attack", "replay_detected", True,
                       details="nonce ya usado (replay detectado)", extra={"username": username, "nonce": nonce}, source="database")
            return False, "nonce_replayed"
        # Recalcular HMAC sobre el mensaje canónico (misma formulación que el servidor)
        # Mensaje: f"{username}|{origen}|{destino}|{cantidad}|{nonce}|{timestamp}"
        try:
            # Asegurar formato consistente: timestamp string con alta precisión
            ts_str = str(timestamp)
            message = f"{username}|{origen}|{destino}|{cantidad}|{nonce}|{ts_str}".encode("utf-8")
            expected_mac = security.compute_hmac(ses["session_key"], message)
        except Exception as e:
            conn.close()
            log_attack("database", "compute_hmac_error", False,
                       details="Error al computar HMAC", extra={"err": str(e)}, source="database")
            return False, "compute_hmac_error"
        # Comparación segura
        if not security.secure_compare(expected_mac, mac):
            conn.close()
            log_attack("test_mac_validation", "tampering", True,
                       details="HMAC inválido al intentar registrar transacción (mensaje modificado o mac corrupta)",
                       extra={"expected_mac": expected_mac.hex(), "observed_mac": mac.hex(), "username": username, "nonce": nonce}, source="database")
            return False, "hmac_mismatch"

    else:
        # Si no hay session_id: aún así, evitar nonce duplicado si nonce se provee
        if nonce:
            c.execute("SELECT id FROM transacciones WHERE user_id = ? AND nonce = ?", (user_id, nonce))
            if c.fetchone():
                conn.close()
                log_attack("test_replay_attack", "replay_detected", True,
                           details="nonce ya usado (replay detectado) - sin session_id", extra={"username": username, "nonce": nonce}, source="database")
                return False, "nonce_replayed"

        # Si no se provee mac/session, no se puede verificar HMAC: registrar advertencia
        if mac is None:
            # registrar transacción pero informar en logger que no hubo firma
            log_attack("database", "register_tx_unsigned", False,
                       details="Transacción sin firma (sin session_id/mac) -- no se verificó integridad",
                       extra={"username": username, "origen": origen, "destino": destino}, source="database")
            # Depends on policy: here permitimos insertar (legacy mode). If quieres DENEGAR, return False.
            pass

    # Insertar la transacción (si pasaron todas las verificaciones)
    try:
        now = datetime.utcnow()
        c.execute("INSERT INTO transacciones (user_id, origen, destino, cantidad, nonce, mac, timestamp) VALUES (?, ?, ?, ?, ?, ?, ?)",
                  (user_id, origen, destino, float(cantidad), nonce, mac, now))
        conn.commit()
        return True, ""
    except Exception as e:
        # Error de BD
        log_attack("database", "register_tx_db_error", False,
                   details="Error al insertar transacción en BD", extra={"err": str(e), "username": username}, source="database")
        return False, "db_error"
    finally:
        conn.close()

def obtener_transacciones(username: str):
    """
    Devuelve lista de tuples (origen, destino, cantidad, timestamp) como strings.
    """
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
    res = []
    for origen, destino, cantidad, ts in filas:
        res.append((str(origen), str(destino), str(cantidad), str(ts)))
    return res
