# load_test_persistent.py
import concurrent.futures
import time
import socket
from client.modules import client_utils
import logging
from pathlib import Path

NUM_CLIENTS = 300
TEST_DURATION = 60  # <-- MODIFICADO: 60 segundos

# --- Configuración del Log ---
LOG_DIR = Path(__file__).parent.parent / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIR / "load_test_persistent.log"


def setup_logging():
    """Configura el logging para que escriba en un archivo y en la consola."""
    for handler in logging.root.handlers[:]:
        logging.root.removeHandler(handler)

    # --- MODIFICADO: Formato de log simplificado ---
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(message)s', # Se quita (levelname)
        handlers=[
            logging.FileHandler(LOG_FILE, mode='w'),
            logging.StreamHandler()
        ]
    )
    # --- FIN MODIFICACIÓN ---


def worker(i):
    """
    Se conecta y mantiene la conexión abierta e inactiva
    durante TEST_DURATION segundos.
    """
    
    # --- NUEVO BLOQUE: Obtener IP y Puerto del cliente ---
    client_addr = "N/A"
    try:
        s = client_utils.connect_ssl()
        # s.getsockname() devuelve la tupla (ip_local, puerto_local)
        client_addr = s.getsockname() 
    except Exception as e:
        # En caso de error de conexión, usamos el ID del worker
        logging.error(f"[Worker {i}] ERROR al conectar: {e}")
        return (i, False, str(e))
    # --- FIN NUEVO BLOQUE ---

    # --- MODIFICADO: Log con la info del cliente ---
    logging.info(f"Cliente {client_addr} - Conectado. Manteniendo conexión...")

    try:
        time.sleep(TEST_DURATION)

    except Exception as e:
        # Log de error también incluye la info del cliente
        logging.error(f"Cliente {client_addr} - Error durante la espera: {e}")
        return (i, False, f"runtime error: {e}")

    finally:
        try:
            s.shutdown(socket.SHUT_RDWR)
            s.close()
        except Exception:
            pass

    # --- MODIFICADO: Log con la info del cliente ---
    logging.info(f"Cliente {client_addr} - Desconectado.")
    return (i, True, "Conexión mantenida y cerrada")


def main():
    setup_logging()

    logging.info(f"Iniciando prueba de {NUM_CLIENTS} conexiones persistentes...")
    logging.info(
        f"Cada cliente se mantendrá conectado durante {TEST_DURATION} segundos."
    )

    start_time = time.time()
    results = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=NUM_CLIENTS) as ex:
        futures = [ex.submit(worker, i) for i in range(NUM_CLIENTS)]
        for f in concurrent.futures.as_completed(futures):
            results.append(f.result())

    end_time = time.time()

    logging.info("\n" + "--- Resultados de la Prueba ---")
    ok = sum(1 for r in results if r[1])
    logging.info(
        f"Conexiones exitosas (conectadas y mantenidas): {ok}/{NUM_CLIENTS}"
    )

    failures = [r for r in results if not r[1]]
    if failures:
        logging.warning("\n" + "Algunas fallas (primeras 10):")
        for f in failures[:10]:
            # El log de fallos usará el ID del worker si no se pudo conectar,
            # o la tupla (ip, puerto) si falló durante la espera.
            logging.warning(f"  - Worker {f[0]}: {f[2]}")

    logging.info(f"\nTiempo total de la prueba: {end_time - start_time:.2f} segundos")
    logging.info(f"Log completo guardado en: {LOG_FILE.resolve()}")


if __name__ == '__main__':
    main()