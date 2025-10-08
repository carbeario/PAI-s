import threading
import random
import string
import time
from pathlib import Path
from client.modules import client_utils

NUM_CLIENTS = 300
MAX_MESSAGE_LENGTH = 144
PERF_LOG = Path(__file__).parent.parent / "logs" / "performance_log.txt"

# Mantener lista de usuarios existentes (para login)
existing_users = []

def random_username(length=6):
    return ''.join(random.choices(string.ascii_lowercase, k=length))

def random_message(length=MAX_MESSAGE_LENGTH):
    return ''.join(random.choices(string.ascii_letters + string.digits + " ", k=length))

def log_performance(client_id, action, duration):
    with open(PERF_LOG, "a") as f:
        f.write(f"[Cliente {client_id}] {action}: {duration:.4f} s\n")

def client_simulation(client_id):
    try:
        conn = client_utils.connect_ssl()

        # Decidir si registrarse o login
        if existing_users and random.random() < 0.5:
            # Login usuario existente
            username, password = random.choice(existing_users)
            choice = "2"
        else:
            # Registro nuevo
            username = f"user_{client_id}_{random_username()}"
            password = "Password123"
            choice = "1"
            existing_users.append((username, password))

        # --- Registro/Login ---
        t0 = time.time()
        conn.recv(1024)  # bienvenida
        conn.sendall(choice.encode('utf-8'))
        conn.recv(1024)  # "Usuario: "
        conn.sendall(username.encode('utf-8'))
        conn.recv(1024)  # "Contraseña: "
        conn.sendall(password.encode('utf-8'))
        response = conn.recv(1024).decode('utf-8')
        t1 = time.time()
        log_performance(client_id, "Registro/Login", t1 - t0)

        # --- Envío de mensaje ---
        t2 = time.time()
        conn.recv(1024)  # "Enviar mensaje"
        message = random_message()
        conn.sendall(message.encode('utf-8'))
        response = conn.recv(1024).decode('utf-8')
        t3 = time.time()
        log_performance(client_id, "Envío mensaje", t3 - t2)

        conn.close()
    except Exception as e:
        with open(PERF_LOG, "a") as f:
            f.write(f"[Cliente {client_id}] Error: {e}\n")

def main():
    # Limpiar log previo
    PERF_LOG.parent.mkdir(exist_ok=True)
    if PERF_LOG.exists():
        PERF_LOG.unlink()

    threads = []
    start_time = time.time()
    for i in range(NUM_CLIENTS):
        t = threading.Thread(target=client_simulation, args=(i,))
        t.start()
        threads.append(t)
        time.sleep(0.01)  # evitar saturar instantáneamente

    for t in threads:
        t.join()
    end_time = time.time()
    total_time = end_time - start_time
    with open(PERF_LOG, "a") as f:
        f.write(f"\nPrueba completada: {NUM_CLIENTS} clientes en {total_time:.2f} segundos\n")
    print(f"Prueba completada: {NUM_CLIENTS} clientes en {total_time:.2f} segundos")
    print(f"Resultados guardados en {PERF_LOG}")

if __name__ == "__main__":
    main()
