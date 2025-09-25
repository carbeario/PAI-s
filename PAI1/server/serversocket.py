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
                if registrar_usuario(username, password):
                    usuario_sesion = username
                    conn.sendall("OK Usuario registrado\n".encode("utf-8"))
                else:
                    conn.sendall("ERROR Usuario ya existe\n".encode("utf-8"))

            # -------- LOGIN --------
            elif comando == "LOGIN" and len(partes) == 3:
                username, password = partes[1], partes[2]
                ok, reason = verificar_usuario(username, password)
                if ok:
                    usuario_sesion = username
                    conn.sendall("OK Login exitoso\n".encode("utf-8"))
                else:
                    conn.sendall(f"ERROR {reason}\n".encode("utf-8"))

            # -------- TRANSACCION --------
            elif comando == "TRANSACCION" and len(partes) == 4:
                if not usuario_sesion:
                    conn.sendall("ERROR Debes iniciar sesión primero\n".encode("utf-8"))
                    continue

                origen, destino, cantidad_str = partes[1], partes[2], partes[3]
                try:
                    cantidad = float(cantidad_str)
                    nonce = secrets.token_hex(16)
                    if registrar_transaccion(usuario_sesion, origen, destino, cantidad, nonce, "", 0):
                        conn.sendall("OK Transacción registrada\n".encode("utf-8"))
                    else:
                        conn.sendall("ERROR Usuario no encontrado\n".encode("utf-8"))
                except ValueError:
                    conn.sendall("ERROR Cantidad inválida\n".encode("utf-8"))

            # -------- VER_TRANSACCIONES --------
            elif comando == "VER_TRANSACCIONES":
                if not usuario_sesion:
                    conn.sendall("ERROR Debes iniciar sesión primero\n".encode("utf-8"))
                    continue
                trans = obtener_transacciones(usuario_sesion)
                if not trans:
                    conn.sendall("".encode("utf-8"))
                else:
                    mensaje = "\n".join([f"{o}|{d}|{c}|{f}" for (o,d,c,f) in trans])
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

