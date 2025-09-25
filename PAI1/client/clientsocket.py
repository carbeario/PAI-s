# clientsocket.py


import socket

HOST = "127.0.0.1"
PORT = 3030

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.connect((HOST, PORT))

    # Elegir registro o login
    opcion = input(s.recv(1024).decode())
    s.sendall(opcion.encode())

    # Nombre y contraseña
    prompt = s.recv(1024).decode()
    nombre = input(prompt)
    s.sendall(nombre.encode())

    prompt = s.recv(1024).decode()
    password = input(prompt)
    s.sendall(password.encode())

    mensaje = s.recv(1024).decode()
    print(mensaje)

    if "incorrectos" in mensaje or "invalida" in mensaje:
        s.close()
    else:
        while True:
            mensaje = input("Tu mensaje: ")
            s.sendall(mensaje.encode())
            if mensaje.lower() == "salir":
                print("Cerrando sesión...")
                break
            data = s.recv(1024)
            print(f"Servidor respondió: {data.decode()}")
