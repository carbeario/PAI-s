
import socket, time

HOST, PORT = "127.0.0.1", 3030

def send_recv(s, cmd):
    s.sendall((cmd + "\n").encode("utf-8"))
    time.sleep(0.05)
    s.settimeout(0.2)
    try:
        return s.recv(4096).decode("utf-8", errors="ignore")
    except:
        return ""

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.connect((HOST, PORT))
    print(send_recv(s, "REGISTRO demo demopass"), end="")
    print(send_recv(s, "LOGIN demo demopass"), end="")
    print(send_recv(s, "TRANSACCION ES001 ES002 10.0"), end="")
    print(send_recv(s, "VER_TRANSACCIONES"), end="")
