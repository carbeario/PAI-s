# load_test.py
import concurrent.futures
import time
from client.modules import client_utils

NUM_CLIENTS = 300
TEST_DURATION = 20  # segundos por cliente (ajustable)

def worker(i):
    try:
        s = client_utils.connect_ssl()
    except Exception as e:
        return (i, False, str(e))
    start = time.time()
    count = 0
    try:
        while time.time() - start < TEST_DURATION:
            try:
                s.sendall(b"PING")
                data = s.recv(1024)
            except Exception:
                break
            count += 1
        s.close()
    except Exception as e:
        return (i, False, f"runtime error: {e}")
    return (i, True, count)

def main():
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=NUM_CLIENTS) as ex:
        futures = [ex.submit(worker, i) for i in range(NUM_CLIENTS)]
        for f in concurrent.futures.as_completed(futures):
            results.append(f.result())
    ok = sum(1 for r in results if r[1])
    print(f"Conexiones exitosas: {ok}/{NUM_CLIENTS}")
    failures = [r for r in results if not r[1]]
    if failures:
        print("Algunas fallas (muestras):", failures[:10])

if __name__ == '__main__':
    main()
