# server_ssl.py
import sys
from pathlib import Path
ROOT_DIR = Path(__file__).parent.parent.resolve()
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import socket
import ssl
import threading
from server.modules import auth, storage, utils

HOST = '0.0.0.0'
PORT = 8443
CERT_FILE = ROOT_DIR / 'certs' / 'cert.pem'
KEY_FILE = ROOT_DIR / 'certs' / 'key.pem'
LOG_FILE = ROOT_DIR / 'logs' / 'server.log'

def log(msg: str):
    """Escribe un mensaje en el log del servidor y en la consola."""
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    timestamp = utils.current_timestamp()
    log_message = f"{timestamp} - {msg}\n"
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(log_message)
    print(log_message.strip())

def handle_client(conn: ssl.SSLSocket, addr):
    """Gestiona la conexión completa con un cliente."""
    log(f"Conexión desde {addr} — Cipher: {conn.cipher()}")
    logged_in_user = None

    try:
        while True:
            data = conn.recv(4096).decode('utf-8').strip()
            if not data:
                log(f"Cliente {addr} desconectado (conexión vacía).")
                break

            parts = data.split(' ', 1)
            command = parts[0].upper()
            payload = parts[1] if len(parts) > 1 else ""

            if command == "REGISTER":
                try:
                    username, password = payload.split('|', 1)
                    if auth.register(username, password):
                        conn.sendall(b"OK Register successful")
                        log(f"Usuario '{username}' registrado desde {addr}.")
                    else:
                        conn.sendall(b"ERROR User already exists")
                        log(f"Intento de registro fallido (usuario ya existe): '{username}' desde {addr}.")
                except ValueError:
                    conn.sendall(b"ERROR Invalid command format")
            
            elif command == "LOGIN":
                try:
                    username, password = payload.split('|', 1)
                    login_status, message = auth.login(username, password)
                    
                    if login_status == "SUCCESS":
                        logged_in_user = username
                        conn.sendall(b"OK Login successful")
                        log(f"Usuario '{username}' ha iniciado sesion desde {addr}.")
                    else:
                        conn.sendall(message.encode('utf-8'))
                        log(f"Intento de login fallido para '{username}' desde {addr}: {message}")
                except ValueError:
                    conn.sendall(b"ERROR Invalid command format")

            # --- NUEVO COMANDO LOGOUT ---
            elif command == "LOGOUT":
                if logged_in_user:
                    log(f"Usuario '{logged_in_user}' ha cerrado sesion desde {addr}.")
                    logged_in_user = None
                    conn.sendall(b"OK Logged out successfully")
                else:
                    conn.sendall(b"ERROR Not logged in")
            # --- FIN NUEVO COMANDO ---

            elif command == "MSG":
                if logged_in_user:
                    if 0 < len(payload) <= 144:
                        storage.add_message(logged_in_user, payload, utils.current_timestamp())
                        conn.sendall(b"OK Message sent")
                        log(f"Mensaje recibido de '{logged_in_user}'.")
                    else:
                        conn.sendall(b"ERROR Message is empty or too long")
                else:
                    conn.sendall(b"ERROR Not logged in")
            
            else:
                conn.sendall(b"ERROR Unknown command")

    except (ssl.SSLError, ConnectionResetError, BrokenPipeError) as e:
        log(f"Error de conexión con {addr}: {e}")
    except Exception as e:
        log(f"Error inesperado manejando cliente {addr}: {e}")
    finally:
        log(f"Cerrando conexión con {addr}.")
        try:
            conn.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        conn.close()

def main():
    try:
        storage.init_db()
        log("Base de datos inicializada correctamente.")
    except Exception as e:
        log(f"FATAL: No se pudo inicializar la base de datos: {e}")
        return

    # --- LÍNEA CORREGIDA ---
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    
    try:
        # Configuraciones de seguridad TLS
        context.minimum_version = ssl.TLSVersion.TLSv1_3
        context.options |= ssl.OP_NO_SSLv2 | ssl.OP_NO_SSLv3 | ssl.OP_NO_COMPRESSION
        context.set_ciphers('TLS_AES_256_GCM_SHA384:TLS_CHACHA20_POLY1305_SHA256:TLS_AES_128_GCM_SHA256')
        log("Contexto SSL configurado para TLS 1.3 con ciphers seguros.")
    except Exception as e:
        log(f"Advertencia: No se pudo aplicar la configuración TLS estricta (puede que OpenSSL sea antiguo): {e}")

    if not CERT_FILE.exists() or not KEY_FILE.exists():
        log(f"FATAL: Certificado ({CERT_FILE}) o clave ({KEY_FILE}) no encontrados.")
        return
    
    try:
        context.load_cert_chain(certfile=CERT_FILE, keyfile=KEY_FILE)
    except Exception as e:
        log(f"FATAL: Error al cargar el certificado o la clave: {e}")
        return

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((HOST, PORT))
        sock.listen(512)
        log(f"Servidor TLS escuchando en {HOST}:{PORT}")

        while True:
            try:
                client, addr = sock.accept()
                connstream = context.wrap_socket(client, server_side=True)
                threading.Thread(target=handle_client, args=(connstream, addr), daemon=True).start()
            except ssl.SSLError as e:
                log(f"Error en handshake TLS desde {addr}: {e}")
                client.close()
            except KeyboardInterrupt:
                log("Servidor detenido manualmente.")
                break

if __name__ == '__main__':
    main()