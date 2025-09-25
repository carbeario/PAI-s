# serversocket.py

import socket
from database import crear_base_datos, verificar_usuario, registrar_usuario

HOST = "127.0.0.1"
PORT = 3030

crear_base_datos()

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.bind((HOST, PORT))
    s.listen()
    print("Servidor escuchando...")

    conn, addr = s.accept()
    with conn:
        print(f"Conectado por {addr}")

        # Elegir registro o login
        conn.sendall("Escribe 'registro' para registrarte o 'login' para iniciar sesión: ".encode("utf-8"))
        opcion = conn.recv(1024).decode().strip().lower()

        conn.sendall(b"Nombre de usuario: ")
        nombre = conn.recv(1024).decode().strip()
        
        conn.sendall("Contraseña: ".encode("utf-8"))
        password = conn.recv(1024).decode().strip()

        if opcion == "registro":
            registrar_usuario(nombre, password)
            conn.sendall(b"Usuario registrado correctamente. Ahora puede enviar mensajes.")
            print(f"Usuario {nombre} registrado")
        elif opcion == "login":
            if not verificar_usuario(nombre, password):
                conn.sendall("Usuario o contraseña incorrectos. Conexion cerrada.".encode("utf-8"))
                print("Autenticacion fallida")
                conn.close()
            else:
                conn.sendall(b"Autenticacion correcta. Puede enviar mensajes.")
                print(f"Usuario {nombre} autenticado")
        else:
            conn.sendall(b"Opcion invalida. Conexion cerrada.")
            conn.close()
        
        # Solo si autenticado o registrado correctamente
        while True:
            try:
                data = conn.recv(1024)
                if not data:
                    print("Cliente desconectado")
                    break
                mensaje = data.decode()
                if mensaje.lower() == "salir":
                    print("Cierre de sesión solicitado por el cliente")
                    break
                print(f"Recibido: {mensaje}")
                conn.sendall(f"Eco: {mensaje}".encode())
            except ConnectionResetError:
                print("El cliente cerró la conexión")
                break
