# client_utils.py
from multiprocessing import context
import os
import socket
import ssl
from pathlib import Path

HOST = 'localhost'
PORT = 8443
ROOT = Path(__file__).parent.parent

def connect_ssl(timeout: float = 5.0):
    context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
    # Forzar TLS 1.3 mínimo
    try:
        context.minimum_version = ssl.TLSVersion.TLSv1_3
    except Exception:
        pass

    # En entornos de pruebas con self-signed, usar cert.pem como CA
    context.check_hostname = False
    context.verify_mode = ssl.CERT_REQUIRED
    CA_FILE = os.path.join("certs", "cert.pem")

    if os.path.exists(CA_FILE):
        context.load_verify_locations(CA_FILE)
    else:
        print("WARNING: CA file not found; connection may fail unless system CA trusts server cert.")
    # Fijar ciphers TLS1.3 (si la plataforma lo soporta)
    tls13_ciphers = ':'.join([
        'TLS_AES_256_GCM_SHA384',
        'TLS_CHACHA20_POLY1305_SHA256',
        'TLS_AES_128_GCM_SHA256'
    ])
    try:
        context.set_ciphers(tls13_ciphers)
    except Exception:
        pass

    sock = socket.create_connection((HOST, PORT), timeout=timeout)
    ssl_sock = context.wrap_socket(sock, server_hostname=HOST)
    # Información de la conexión
    try:
        print(f"Connected -> cipher: {ssl_sock.cipher()} | peercert: {ssl_sock.getpeercert(binary_form=False)}")
    except Exception:
        pass
    return ssl_sock
