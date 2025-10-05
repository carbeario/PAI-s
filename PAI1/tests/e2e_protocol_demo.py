#e2e_protocol_demo.py

import socket
import time
import hmac
import hashlib
import secrets

HOST, PORT = "127.0.0.1", 3030

def recv_all(s, timeout=0.2):
    s.settimeout(timeout)
    try:
        return s.recv(8192).decode("utf-8", errors="ignore")
    except Exception:
        return ""

def send_recv(s, cmd):
    s.sendall((cmd + "\n").encode("utf-8"))
    time.sleep(0.05)
    return recv_all(s)

def parse_login_response(resp: str):
    # Ejemplo esperado:
    # OK Inicio de sesión exitoso SESSION_ID <sid> SESSION_KEY <keyhex>\n
    parts = resp.strip().split()
    if not resp.startswith("OK"):
        return None, None
    try:
        # buscar tokens
        if "SESSION_ID" in parts and "SESSION_KEY" in parts:
            sid_idx = parts.index("SESSION_ID") + 1
            sk_idx = parts.index("SESSION_KEY") + 1
            sid = parts[sid_idx]
            sk_hex = parts[sk_idx]
            return sid, sk_hex
    except Exception:
        pass
    return None, None

def make_hmac_hex(session_key_bytes: bytes, username: str, origen: str, destino: str, cantidad: str, nonce: str, timestamp_str: str):
    message = f"{username}|{origen}|{destino}|{cantidad}|{nonce}|{timestamp_str}".encode("utf-8")
    mac = hmac.new(session_key_bytes, message, hashlib.sha256).hexdigest()
    return mac

def main():
    username = "demo"
    password = "demopass"
    origen = "ES001"
    destino = "ES002"
    cantidad = "10.0"

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((HOST, PORT))

        # Registro (ignore si ya existe)
        print("-> REGISTRO", username)
        r = send_recv(s, f"REGISTRO {username} {password}")
        print(r, end="")

        # Login
        print("-> LOGIN", username)
        r = send_recv(s, f"LOGIN {username} {password}")
        print(r, end="")
        sid, sk_hex = parse_login_response(r)
        if not sid or not sk_hex:
            print("[ERROR] No se obtuvo SESSION_ID/SESSION_KEY del servidor. Respuesta:", r)
            return
        session_key = bytes.fromhex(sk_hex)
        print(f"[INFO] SESSION_ID={sid} SESSION_KEY(len)={len(session_key)} bytes")

        # Preparar TRANSACCION firmada
        nonce = secrets.token_hex(16)
        timestamp_str = str(time.time())
        mac_hex = make_hmac_hex(session_key, username, origen, destino, cantidad, nonce, timestamp_str)

        tx_cmd = f"TRANSACCION {origen} {destino} {cantidad} {nonce} {timestamp_str} {mac_hex}"
        print("-> TRANSACCION (signed)")
        r = send_recv(s, tx_cmd)
        print(r, end="")

        # Ver transacciones
        print("-> VER_TRANSACCIONES")
        r = send_recv(s, "VER_TRANSACCIONES")
        print(r, end="")

        # Logout
        print("-> LOGOUT")
        r = send_recv(s, "LOGOUT")
        print(r, end="")

if __name__ == "__main__":
    main()
