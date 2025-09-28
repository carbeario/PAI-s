# tests/test_replay_attack.py
import unittest
import time
from tests.utils.attack_logger import log_attack
from tests.test_mac_validation import generar_hmac, SECRET_KEY

_USED_NONCES = set()

def build_message(message: str, nonce: str, ts: float) -> bytes:
    return f"{nonce}|{ts}|{message}".encode("utf-8")

def verify_and_consume(nonce: str, timestamp: float, mac: str, payload: bytes, allowed_skew_seconds: int = 30):
    now = time.time()
    if abs(now - timestamp) > allowed_skew_seconds:
        return False, "timestamp_out_of_window"
    if nonce in _USED_NONCES:
        return False, "nonce_replayed"
    if generar_hmac(payload, SECRET_KEY) != mac:
        return False, "mac_invalid"
    _USED_NONCES.add(nonce)
    return True, "ok"

class TestReplayAttack(unittest.TestCase):
    def setUp(self):
        _USED_NONCES.clear()
        self.nonce = "nonce-replay-1"
        self.ts = time.time()
        self.message = "pago: 50"

    def test_replay_attack_reinjection(self):
        payload = build_message(self.message, self.nonce, self.ts)
        mac = generar_hmac(payload, SECRET_KEY)

        # Receptor procesa correctamente la primera vez
        ok, reason = verify_and_consume(self.nonce, self.ts, mac, payload)
        log_attack("test_replay_attack", "replay_first", False if ok else True,
                   details=f"first check: {reason}", extra={"nonce": self.nonce, "reason": reason})
        self.assertTrue(ok)

        # Atacante reenvía el mismo paquete (replay)
        ok2, reason2 = verify_and_consume(self.nonce, self.ts, mac, payload)
        attack_detected = not ok2
        log_attack("test_replay_attack", "replay_detected", attack_detected,
                   details=f"second check (replay): {reason2}", extra={"nonce": self.nonce, "reason": reason2})
        self.assertFalse(ok2)

    def test_replay_with_old_timestamp(self):
        old_ts = time.time() - 3600  # 1 hora atrás
        payload = build_message(self.message, "nonce-old", old_ts)
        mac = generar_hmac(payload, SECRET_KEY)
        ok, reason = verify_and_consume("nonce-old", old_ts, mac, payload, allowed_skew_seconds=60)
        attack_detected = not ok
        log_attack("test_replay_attack", "timestamp_replay_or_stale", attack_detected,
                   details=f"timestamp check: {reason}", extra={"nonce": "nonce-old", "reason": reason})
        self.assertFalse(ok)

if __name__ == "__main__":
    unittest.main()
