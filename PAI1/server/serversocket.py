import socket
import secrets
import threading
from server.database import (
    inicializar_con_datos,
    verificar_usuario,
    registrar_usuario,
    registrar_transaccion,
    obtener_transacciones
)

HOST = "127.0.0.1"

PORT = 3030

# Protección básica contra fuerza bruta
FAILED_LOGINS = {}
LOCKED_UNTIL = {}
MAX_ATTEMPTS = 5
COOLDOWN_SECONDS = 60

def _is_locked(user):
    import time
    return time.time() < LOCKED_UNTIL.get(user, 0)

def _register_fail(user):
    import time
    FAILED_LOGINS[user] = FAILED_LOGINS.get(user, 0) + 1
    if FAILED_LOGINS[user] >= MAX_ATTEMPTS:
        LOCKED_UNTIL[user] = time.time() + COOLDOWN_SECONDS
        FAILED_LOGINS[user] = 0

def _reset_fail(user):
    FAILED_LOGINS.pop(user, None)
    LOCKED_UNTIL.pop(user, None)



def manejar_cliente(conn, addr):
    print(f"Conectado por {addr}")
    usuario_sesion = None  # Usuario conectado en esta sesión

    try:
        while True:
            data = conn.recv(4096)
            if not data:
                break
            texto = data.decode("utf-8").strip()
            partes = texto.split()
            if not partes:
                conn.sendall("ERROR Comando vacío\n".encode("utf-8"))
                continue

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
                    conn.sendall("OK Inicio de sesión exitoso\n".encode("utf-8"))
                else:
                    _register_fail(username)
                    conn.sendall(f"ERROR Inicio de sesión fallido: {reason}\n".encode("utf-8"))

            # -------- LOGOUT --------
            elif comando == "LOGOUT":
                usuario_sesion = None
                conn.sendall("OK Sesión cerrada\n".encode("utf-8"))

            # -------- TRANSACCION --------
            elif comando == "TRANSACCION" and len(partes) == 4:
                if not usuario_sesion:
                    conn.sendall("ERROR Debes iniciar sesión primero\n".encode("utf-8"))
                    continue

                origen, destino, cantidad_str = partes[1], partes[2], partes[3]
                try:
                    _ = float(cantidad_str)
                except ValueError:
                    conn.sendall("ERROR Cantidad inválida\n".encode("utf-8"))
                    continue

                registrar_transaccion(usuario_sesion, origen, destino, cantidad_str, None, None, 0)
                conn.sendall("OK Transferencia realizada con integridad\n".encode("utf-8"))

            # -------- VER_TRANSACCIONES --------
            elif comando == "VER_TRANSACCIONES":
                if not usuario_sesion:
                    conn.sendall("ERROR Debes iniciar sesión primero\n".encode("utf-8"))
                    continue

                trans = obtener_transacciones(usuario_sesion)
                if not trans:
                    conn.sendall("NO_DATA\n".encode("utf-8"))
                else:
                    mensaje = "\n".join([f"{o}|{d}|{c}|{f}" for (o,d,c,f) in trans]) + "\n"
                    conn.sendall(mensaje.encode("utf-8"))

            else:
                conn.sendall("ERROR Comando no reconocido\n".encode("utf-8"))

    except ConnectionResetError:
        print(f"Cliente {addr} desconectado abruptamente")
    finally:
        conn.close()


def main():
    inicializar_con_datos()
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((HOST, PORT))
        s.listen()
        print(f"Servidor escuchando en {HOST}:{PORT}")
        while True:
            conn, addr = s.accept()
            # Cada cliente se maneja en un thread separado
            threading.Thread(target=manejar_cliente, args=(conn, addr), daemon=True).start()


if __name__ == "__main__":
    main()

