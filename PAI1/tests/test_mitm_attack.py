# tests/test_mitm_attack.py


import unittest
from utils.attack_logger import log_attack
from test_mac_validation import generar_hmac, SECRET_KEY

def build_payload(message: str, session_id: str, nonce: str) -> bytes:
    return f"{session_id}|{nonce}|{message}".encode("utf-8")

class TestMITMAttack(unittest.TestCase):
    def setUp(self):
        self.session_id = "session-1234"
        self.nonce = "nonce-mitm-1"
        self.message = "operacion: transfer 100"

    def test_mitm_active_modification(self):
        payload = build_payload(self.message, self.session_id, self.nonce)
        mac = generar_hmac(payload, SECRET_KEY)

        mitm_payload = build_payload("operacion: transfer 1000", self.session_id, self.nonce)
        mitm_mac = "00"*32  # atacante no puede generar MAC válida
        detected = (generar_hmac(mitm_payload, SECRET_KEY) != mac)
        log_attack("test_mitm_attack", "mitm_modification", detected,
                   details="MITM modificó el payload; mac cambiado",
                   extra={"expected_mac": mac, "observed_mac": mitm_mac, "session_id": self.session_id},
                   source="simulated_mitm")
        self.assertTrue(detected)

    def test_mitm_relay_to_other_session(self):
        payload = build_payload(self.message, self.session_id, self.nonce)
        mac = generar_hmac(payload, SECRET_KEY)

        forwarded_session = "session-9999"
        forwarded_payload = build_payload(self.message, forwarded_session, self.nonce)
        forwarded_mac = generar_hmac(forwarded_payload, SECRET_KEY)
        detected = (forwarded_mac != mac)
        log_attack("test_mitm_attack", "mitm_relay_session_mismatch", detected,
                   details="MITM reenvió payload a distinta sesión; binding falla",
                   extra={"original_session": self.session_id, "forwarded_session": forwarded_session,
                          "expected_mac": mac, "observed_mac": forwarded_mac},
                   source="simulated_mitm")
        self.assertTrue(detected)

if __name__ == "__main__":
    unittest.main()
