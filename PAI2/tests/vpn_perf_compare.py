# vpn_perf_compare.py
import time
from client.modules import client_utils

def measure(iterations=100):
    s = client_utils.connect_ssl()
    t0 = time.time()
    for _ in range(iterations):
        s.sendall(b"PING")
        try:
            s.recv(1024)
        except Exception:
            break
    t1 = time.time()
    try:
        s.close()
    except Exception:
        pass
    return (t1 - t0) / iterations

if __name__ == '__main__':
    base = measure()
    print(f"RTT medio sin VPN: {base*1000:.2f} ms")
    print("Ahora activa VPN (stunnel/OpenVPN) y vuelve a ejecutar para comparar.")
