import socket
import ssl
from pathlib import Path

HOST = 'localhost'
PORT = 8080
CERT_FILE = Path(__file__).parent.parent / "certs" / "cert.pem"

def connect_ssl():
    """Conecta al servidor SSL y devuelve el socket seguro"""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False  # solo para pruebas locales
    context.verify_mode = ssl.CERT_NONE  # no validamos certificado en local

    sock = socket.create_connection((HOST, PORT))
    ssl_sock = context.wrap_socket(sock, server_hostname=HOST)
    return ssl_sock
