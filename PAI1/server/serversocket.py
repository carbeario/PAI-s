# serversocket.py

"""
Servidor TCP seguro (protocolo simple de texto).
Comandos aceptados (línea por línea, separados por espacios):
 - REGISTRO <username> <password>
 - LOGIN <username> <password>          -> devuelve SESSION_ID <sid> SESSION_KEY <hex>
 - LOGOUT
 - TRANSACCION <origen> <destino> <cantidad> <nonce> <timestamp> <hmac_hex>
 - VER_TRANSACCIONES

Notas:
 - TRANSACCION requiere que el cliente haya hecho LOGIN y use la SESSION_KEY devuelta
   para calcular HMAC sobre la cadena:
     "{username}|{origen}|{destino}|{cantidad}|{nonce}|{timestamp}"
 - Las validaciones (HMAC, nonce, timestamp, binding) se realizan en server/database.py
   (funcion registrar_transaccion(..., session_id=...)) que también registra intentos
   en el attack_logger.
"""
import socket
import threading
import time
import secrets
import os

from server import security
from server.database import (
    inicializar_con_datos,
    verificar_usuario,
    registrar_usuario,
    registrar_transaccion,
    obtener_transacciones,
    crear_sesion,
    obtener_sesion,
    invalidar_sesion,
    get_user_id
)

# Import attack logger robustemente (compatibilidad tests vs utils)
try:
    from utils.attack_logger import log_attack
except Exception:
    try:
        from tests.utils.attack_logger import log_attack
    except Exception:
        # Fallback dummy logger
        def log_attack(*_, **__):
            pass

HOST = "127.0.0.1"
PORT = 3030

# Protecciones contra fuerza bruta
FAILED_LOGINS = {}
LOCKED_UNTIL = {}
MAX_ATTEMPTS = 5
COOLDOWN_SECONDS = 60

def _is_locked(user):
    return time.time() < LOCKED_UNTIL.get(user, 0)

def _register_fail(user):
    FAILED_LOGINS[user] = FAILED_LOGINS.get(user, 0) + 1
    if FAILED_LOGINS[user] >= MAX_ATTEMPTS:
        LOCKED_UNTIL[user] = time.time() + COOLDOWN_SECONDS
        FAILED_LOGINS[user] = 0

def _reset_fail(user):
    FAILED_LOGINS.pop(user, None)
    LOCKED_UNTIL.pop(user, None)

# Parámetros de seguridad
TIMESTAMP_WINDOW = 30.0   # segundos de tolerancia para timestamp
NONCE_EXPIRY_SECONDS = 300.0  # tiempo que consideramos nonces válidos en DB (gestiona DB)

# Helper para parsear la respuesta de LOGIN y extraer SESSION_ID/SESSION_KEY si vienen en la línea OK
def _format_session_response(sid: str, skey: bytes) -> str:
    return f"OK Inicio de sesión exitoso SESSION_ID {sid} SESSION_KEY {skey.hex()}\n"

def manejar_cliente(conn: socket.socket, addr):
    print(f"[INFO] Conectado por {addr}")
    usuario_sesion = None  # username
    session_id = None      # session id asociado a este socket (si existe)

    # Recomendar settimeout? Mantengo comportamiento de lectura lineal.
    try:
        while True:
            data = conn.recv(8192)
            if not data:
                break
            texto = data.decode("utf-8", errors="ignore").strip()
            if not texto:
                conn.sendall("ERROR Comando vacío\n".encode("utf-8"))
                continue

            partes = texto.split()
            comando = partes[0].upper()

            # -------- REGISTRO --------
            if comando == "REGISTRO" and len(partes) == 3:
                username, password = partes[1], partes[2]
                ok = registrar_usuario(username, password)
                if ok:
                    conn.sendall("OK Usuario registrado exitosamente\n".encode("utf-8"))
                else:
                    conn.sendall("ERROR Usuario ya registrado\n".encode("utf-8"))

            # -------- LOGIN --------
            elif comando == "LOGIN" and len(partes) == 3:
                username, password = partes[1], partes[2]
                if _is_locked(username):
                    conn.sendall("ERROR Inicio de sesión bloqueado temporalmente\n".encode("utf-8"))
                    continue
                ok, reason = verificar_usuario(username, password)
                if ok:
                    usuario_sesion = username
                    _reset_fail(username)
                    # Crear sesión persistente con clave fuerte
                    sid = secrets.token_hex(16)
                    skey = secrets.token_bytes(security.KEY_SIZE)
                    created_ok, creason = crear_sesion(sid, username, skey)
                    if not created_ok:
                        # Fallback: si no pudo crear sesión en DB, informamos error
                        conn.sendall(f"ERROR No se pudo crear sesión: {creason}\n".encode("utf-8"))
                        continue
                    session_id = sid
                    conn.sendall(_format_session_response(sid, skey).encode("utf-8"))
                else:
                    _register_fail(username)
                    conn.sendall(f"ERROR Inicio de sesión fallido: {reason}\n".encode("utf-8"))

            # -------- LOGOUT --------
            elif comando == "LOGOUT":
                if session_id:
                    invalidar_sesion(session_id)
                usuario_sesion = None
                session_id = None
                conn.sendall("OK Sesión cerrada\n".encode("utf-8"))

            # -------- TRANSACCION --------
            # Nuevo formato requerido:
            # TRANSACCION <origen> <destino> <cantidad> <nonce> <timestamp> <hmac_hex>
            elif comando == "TRANSACCION" and len(partes) == 7:
                if not usuario_sesion:
                    conn.sendall("ERROR Debes iniciar sesión primero\n".encode("utf-8"))
                    continue
                if not session_id:
                    conn.sendall("ERROR Sesión no inicializada\n".encode("utf-8"))
                    continue

                origen, destino, cantidad_str, nonce, timestamp_str, hmac_hex = partes[1:]

                # validar cantidad numérica
                try:
                    cantidad_val = float(cantidad_str)
                except ValueError:
                    conn.sendall("ERROR Cantidad inválida\n".encode("utf-8"))
                    continue

                # validar timestamp parseable
                try:
                    ts = float(timestamp_str)
                except Exception:
                    # Registrar en logger de ataques: timestamp inválido
                    log_attack("test_replay_attack", "timestamp_replay_or_stale", True,
                               details="invalid timestamp format", extra={"timestamp_str": timestamp_str, "username": usuario_sesion},
                               source="server", session_id=session_id)
                    conn.sendall("ERROR TRANSACCION REJECTED invalid_timestamp\n".encode("utf-8"))
                    continue

                # comprobar ventana temporal
                now = time.time()
                if abs(now - ts) > TIMESTAMP_WINDOW:
                    log_attack("test_replay_attack", "timestamp_replay_or_stale", True,
                               details="timestamp fuera de ventana", extra={"now": now, "ts": ts, "window": TIMESTAMP_WINDOW, "username": usuario_sesion},
                               source="server", session_id=session_id)
                    conn.sendall("ERROR TRANSACCION REJECTED timestamp_out_of_window\n".encode("utf-8"))
                    continue

                # validar formato del hmac hex
                try:
                    mac_bytes = bytes.fromhex(hmac_hex)
                except Exception:
                    log_attack("test_mac_validation", "tampering", True,
                               details="invalid hmac hex format", extra={"hmac_hex": hmac_hex, "username": usuario_sesion},
                               source="server", session_id=session_id)
                    conn.sendall("ERROR TRANSACCION REJECTED invalid_hmac_format\n".encode("utf-8"))
                    continue

                # Delegar validación completa a registrar_transaccion (la cual verificará binding, nonce, HMAC y registrará en DB)
                # registrar_transaccion devuelve (True,"") o (False,"reason")
                ok, reason = registrar_transaccion(usuario_sesion, origen, destino, cantidad_val, nonce, mac_bytes, ts, session_id=session_id)
                if not ok:
                    # registrar_transaccion YA llama a log_attack(...) en los distintos fallos; aquí solo informamos al cliente
                    conn.sendall(f"ERROR TRANSACCION REJECTED {reason}\n".encode("utf-8"))
                    continue

                # todo ok
                conn.sendall("OK Transferencia realizada con integridad\n".encode("utf-8"))

            # -------- VER_TRANSACCIONES --------
            elif comando == "VER_TRANSACCIONES":
                if not usuario_sesion:
                    conn.sendall("ERROR Debes iniciar sesión primero\n".encode("utf-8"))
                    continue
                rows = obtener_transacciones(usuario_sesion)
                if not rows:
                    conn.sendall("NO_DATA\n".encode("utf-8"))
                else:
                    # cada fila: origen|destino|cantidad|timestamp
                    mensaje = "\n".join([f"{o}|{d}|{c}|{f}" for (o, d, c, f) in rows]) + "\n"
                    conn.sendall(mensaje.encode("utf-8"))

            else:
                conn.sendall("ERROR Comando no reconocido o formato inválido\n".encode("utf-8"))

    except ConnectionResetError:
        print(f"[WARN] Cliente {addr} desconectado abruptamente")
    except Exception as e:
        print(f"[ERROR] excepción manejando cliente {addr}: {e!r}")
    finally:
        # invalidar sesión en cierre de conexión
        try:
            if session_id:
                invalidar_sesion(session_id)
        except Exception:
            pass
        conn.close()
        print(f"[INFO] Conexión cerrada {addr}")

def main():
    inicializar_con_datos()
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((HOST, PORT))
        s.listen()
        print(f"[INFO] Servidor escuchando en {HOST}:{PORT}")
        while True:
            conn, addr = s.accept()
            threading.Thread(target=manejar_cliente, args=(conn, addr), daemon=True).start()

if __name__ == "__main__":
    main()
