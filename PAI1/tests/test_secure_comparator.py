# tests/test_secure_comparator.py
import unittest
import time
import hmac
from statistics import mean
from tests.utils.attack_logger import log_attack
from tests.test_mac_validation import generar_hmac, SECRET_KEY

def insecure_compare(a: str, b: str) -> bool:
    # comparación vulnerable a timing attacks (retorna tan pronto como difiere)
    if len(a) != len(b):
        return False
    for i in range(len(a)):
        if a[i] != b[i]:
            return False
    return True

def secure_compare(a: str, b: str) -> bool:
    return hmac.compare_digest(a, b)

class TestSecureComparator(unittest.TestCase):
    def test_insecure_vs_secure_functional(self):
        msg = b"mensaje secreto"
        mac = generar_hmac(msg, SECRET_KEY)
        fake = "0" + mac[1:]

        insecure_result = insecure_compare(mac, fake)
        secure_result = secure_compare(mac, fake)

        log_attack("test_secure_comparator", "insecure_compare_used", insecure_result,
                   details="Resultado de insecure_compare (==) con mac vs fake",
                   extra={"insecure_result": insecure_result})
        log_attack("test_secure_comparator", "secure_compare_used", secure_result,
                   details="Resultado de hmac.compare_digest con mac vs fake",
                   extra={"secure_result": secure_result})

        # funcionalmente ambos son False (no vulneración por ahora)
        self.assertFalse(secure_result)

    def test_timing_demo_attack(self):
        """
        Demostración: el atacante hace muchas comparaciones con el comparador inseguro
        midiendo el tiempo para intentar inferir el MAC byte a byte.
        Esto es solo una demo limitada (no confirma explotación real).
        """
        msg = b"otra cadena"
        mac = generar_hmac(msg, SECRET_KEY)
        # attacker tries to measure time differences comparing mac with guesses that differ increasing prefix
        def measure(compare_fn, guess):
            start = time.perf_counter()
            _ = compare_fn(mac, guess)
            return time.perf_counter() - start

        # build guesses with matching prefix lengths
        times_insecure = []
        for prefix_len in range(1, 6):  # solo primeras 5 longitudes para demo rápida
            guess = mac[:prefix_len] + ("0" * (len(mac) - prefix_len))
            t = measure(insecure_compare, guess)
            times_insecure.append(t)

        times_secure = []
        for prefix_len in range(1, 6):
            guess = mac[:prefix_len] + ("0" * (len(mac) - prefix_len))
            t = measure(secure_compare, guess)
            times_secure.append(t)

        avg_insecure = mean(times_insecure)
        avg_secure = mean(times_secure)

        # If insecure times are noticeably larger than secure times, attacker could derive info (demo)
        attacker_can_infer = avg_insecure > avg_secure * 1.1  # umbral arbitrario de demo

        log_attack("test_secure_comparator", "timing_demo", attacker_can_infer,
                   details=f"timing demo avg_insecure={avg_insecure:.6f}, avg_secure={avg_secure:.6f}",
                   extra={"avg_insecure": avg_insecure, "avg_secure": avg_secure})

        # No requerimos exploit real; afirmamos que secure compare resiste a la demostración
        self.assertFalse(attacker_can_infer)

if __name__ == "__main__":
    unittest.main()
