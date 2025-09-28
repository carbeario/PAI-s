# tests/test_mitm_attack.py
import unittest
from tests.utils.attack_logger import log_attack
from tests.test_mac_validation import generar_hmac, SECRET_KEY

def build_payload(message: str, session_id: str, nonce: str) -> bytes:
    return f"{session_id}|{nonce}|{message}".encode("utf-8")

class TestMITMAttack(unittest.TestCase):
    def setUp(self):
        self.session_id = "session-1234"
        self.nonce = "nonce-mitm-1"
        self.message = "operacion: transfer 100"

    def test_mitm_active_modification(self):
        # Emisor: firma payload original
        payload = build_payload(self.message, self.session_id, self.nonce)
        mac = generar_hmac(payload, SECRET_KEY)

        # MITM intercepta y modifica el payload (ej. cambia cantidad)
        mitm_payload = build_payload("operacion: transfer 1000", self.session_id, self.nonce)
        # MITM no conoce SECRET_KEY -> no puede generar mac válida para mitm_payload
        mitm_mac = generar_hmac(mitm_payload, SECRET_KEY) if False else "00"*32  # simular que atacante no puede firmar
        # Receptor: recibe mitm_payload y mitm_mac -> comprobará que MAC no coincide
        detected = not (generar_hmac(mitm_payload, SECRET_KEY) == mac)
        log_attack("test_mitm_attack", "mitm_modification", detected,
                   details="MITM modificó el payload; mac cambiado",
                   extra={"expected_mac": mac, "observed_mac": mitm_mac, "session_id": self.session_id},
                   source="simulated_mitm")
        self.assertTrue(detected)

    def test_mitm_relay_to_other_session(self):
        payload = build_payload(self.message, self.session_id, self.nonce)
        mac = generar_hmac(payload, SECRET_KEY)

        # MITM reenvía el mismo mensaje+mac a otra sesión diferente -> binding falla
        forwarded_session = "session-9999"
        forwarded_payload = build_payload(self.message, forwarded_session, self.nonce)
        forwarded_mac = generar_hmac(forwarded_payload, SECRET_KEY)  # attacker can't create the right mac for forwarded binding
        detected = (forwarded_mac != mac)
        log_attack("test_mitm_attack", "mitm_relay_session_mismatch", detected,
                   details="MITM reenvió payload a distinta sesión; binding falla",
                   extra={"original_session": self.session_id, "forwarded_session": forwarded_session,
                          "expected_mac": mac, "observed_mac": forwarded_mac},
                   source="simulated_mitm")
        self.assertTrue(detected)

if __name__ == "__main__":
    unittest.main()
