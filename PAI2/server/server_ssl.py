import sys
from pathlib import Path

# --- Agregar la carpeta raíz al path ---
ROOT_DIR = Path(__file__).parent.parent.resolve()
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import socket
import ssl
import threading
from modules import auth, storage, utils  # importa desde el paquete modules

# --- Configuración del servidor ---
HOST = '0.0.0.0'
PORT = 8080
CERT_FILE = ROOT_DIR / "certs" / "cert.pem"
KEY_FILE = ROOT_DIR / "certs" / "key.pem"
LOG_FILE = ROOT_DIR / "logs" / "server.log"

def log(message: str):
    """Escribe un mensaje en el log y en consola"""
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{utils.current_timestamp()}] {message}\n")
    print(message)

def send_utf8(conn, message: str):
    """Envía un mensaje codificado en UTF-8"""
    conn.sendall(message.encode('utf-8'))

def recv_utf8(conn, bufsize=1024):
    """Recibe datos y los decodifica como UTF-8"""
    return conn.recv(bufsize).decode('utf-8').strip()

def handle_client(connstream, addr):
    log(f"Conexión desde {addr}")
    try:
        send_utf8(connstream, "Bienvenido al servidor SSL Road Warrior.\n")
        send_utf8(connstream, "1=Registro, 2=Login: ")
        choice = recv_utf8(connstream)

        send_utf8(connstream, "Usuario: ")
        username = recv_utf8(connstream)

        send_utf8(connstream, "Contraseña: ")
        password = recv_utf8(connstream)

        if choice == "1":
            if auth.register(username, password):
                send_utf8(connstream, "Registro correcto.\n")
                log(f"Usuario registrado: {username}")
            else:
                send_utf8(connstream, "Usuario ya existe.\n")
        elif choice == "2":
            if auth.login(username, password):
                send_utf8(connstream, "Login correcto.\n")
                log(f"Usuario conectado: {username}")
            else:
                send_utf8(connstream, "Login fallido.\n")
                log(f"Login fallido: {username}")
                connstream.close()
                return
        else:
            send_utf8(connstream, "Opción inválida.\n")
            connstream.close()
            return

        send_utf8(connstream, "Enviar mensaje (max 144 chars): ")
        text = recv_utf8(connstream)[:144]
        storage.add_message(username, text, utils.current_timestamp())
        send_utf8(connstream, "Mensaje recibido.\n")
        log(f"Mensaje de {username}: {text}")

    except Exception as e:
        log(f"Error con {addr}: {e}")
    finally:
        try:
            connstream.shutdown(socket.SHUT_RDWR)
        except:
            pass
        connstream.close()

def main():
    storage.init_db()
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile=str(CERT_FILE), keyfile=str(KEY_FILE))
    context.options |= ssl.OP_NO_TLSv1 | ssl.OP_NO_TLSv1_1  # solo TLS >= 1.2

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind((HOST, PORT))
    sock.listen(5)
    log(f"Servidor SSL escuchando en {HOST}:{PORT}")

    while True:
        client, addr = sock.accept()
        connstream = context.wrap_socket(client, server_side=True)
        threading.Thread(target=handle_client, args=(connstream, addr), daemon=True).start()

if __name__ == "__main__":
    main()
