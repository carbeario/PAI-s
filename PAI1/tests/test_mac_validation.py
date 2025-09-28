# tests/test_mac_validation.py


import hmac
import hashlib
import unittest
import os
import random
import string
from tests.utils.attack_logger import log_attack

SECRET_KEY = os.environ.get("SECRET_KEY", "una_clave_secreta_fuerte_y_compartida").encode()

def generar_hmac(message_bytes: bytes, key: bytes) -> str:
    return hmac.new(key, message_bytes, hashlib.sha256).hexdigest()

def validador_hmac(message_received: str, expected_hmac: str, key: bytes) -> bool:
    message_bytes = message_received.encode('utf-8')
    calculated_hmac = generar_hmac(message_bytes, key)
    return hmac.compare_digest(calculated_hmac, expected_hmac)

# --- Attacker helpers ---
def attacker_bruteforce_fake_hmac(message: str, attempts: int = 500) -> str:
    """
    Simula un atacante que intenta adivinar un HMAC por fuerza bruta (solo demo).
    No puede generar el HMAC real sin la clave, así que esto debe fallar prácticamente siempre.
    """
    for _ in range(attempts):
        guess = ''.join(random.choice('0123456789abcdef') for _ in range(64))
        # retorno el primer intento fallido (simulamos varios intentos); en la práctica ninguno coincide
    return guess

class TestMACValidation(unittest.TestCase):
    def setUp(self):
        self.message = "Este es el mensaje original."
        self.hmac_original = generar_hmac(self.message.encode('utf-8'), SECRET_KEY)

    def test_message_correct(self):
        ok = validador_hmac(self.message, self.hmac_original, SECRET_KEY)
        log_attack("test_mac_validation", "integrity_ok", False,
                   details="Mensaje original con HMAC correcto.")
        self.assertTrue(ok)

    def test_message_altered_detects_tampering(self):
        # Emisor: genera hmac del mensaje original
        altered_message = "Este es el mensaje modificado por un atacante."
        # Receptor: compara con el HMAC original (no coincide)
        ok = validador_hmac(altered_message, self.hmac_original, SECRET_KEY)
        attack_detected = not ok
        log_attack("test_mac_validation", "tampering", attack_detected,
                   details=f"Mensaje alterado. expected_hmac={self.hmac_original}")
        self.assertFalse(ok)

    def test_attack_try_forged_hmac(self):
        # Atacante intenta adivinar un HMAC (demo, limitado)
        fake = attacker_bruteforce_fake_hmac(self.message, attempts=100)
        ok = validador_hmac(self.message, fake, SECRET_KEY)
        attack_success = ok  # si True => atacante consiguió falsificar la firma (debe ser False)
        log_attack("test_mac_validation", "forged_hmac_attempt", attack_success,
                   details=f"HMAC falsificado intentado: {fake}")
        # Afirmamos que el atacante NO logró falsificar (prácticamente siempre)
        self.assertFalse(attack_success)

if __name__ == "__main__":
    unittest.main()
