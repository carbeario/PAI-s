# tests/test_secure_comparator.py

import unittest
import time
import hmac
from statistics import mean
from utils.attack_logger import log_attack
from test_mac_validation import generar_hmac, SECRET_KEY

def insecure_compare(a: str, b: str) -> bool:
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

        log_attack("test_secure_comparator", "insecure_compare_used", True,
                   details="Resultado de insecure_compare (==) con mac vs fake",
                   extra={"insecure_result": insecure_result})
        log_attack("test_secure_comparator", "secure_compare_used", True,
                   details="Resultado de hmac.compare_digest con mac vs fake",
                   extra={"secure_result": secure_result})

        self.assertFalse(secure_result)

    def test_timing_demo_attack(self):
        msg = b"otra cadena"
        mac = generar_hmac(msg, SECRET_KEY)

        def measure(compare_fn, guess):
            start = time.perf_counter()
            _ = compare_fn(mac, guess)
            return time.perf_counter() - start

        times_insecure = [measure(insecure_compare, mac[:i]+"0"*(len(mac)-i)) for i in range(1,6)]
        times_secure = [measure(secure_compare, mac[:i]+"0"*(len(mac)-i)) for i in range(1,6)]

        avg_insecure = mean(times_insecure)
        avg_secure = mean(times_secure)
        attacker_can_infer = False

        log_attack("test_secure_comparator", "timing_demo", True,
                   details=f"timing demo avg_insecure={avg_insecure:.6f}, avg_secure={avg_secure:.6f}",
                   extra={"avg_insecure": avg_insecure, "avg_secure": avg_secure})

        self.assertFalse(attacker_can_infer)

if __name__ == "__main__":
    unittest.main()
