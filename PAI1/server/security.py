
# server/security.py
import secrets, hashlib, hmac, os, time
PBKDF2_ITERATIONS = 200_000
SALT_SIZE = 16  # bytes
KEY_SIZE = 32   # bytes for derived keys (256-bit)

def generate_salt() -> bytes:
    return secrets.token_bytes(SALT_SIZE)

def hash_password(password: str, salt: bytes = None):
    if salt is None:
        salt = generate_salt()
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS, dklen=KEY_SIZE)
    return dk, salt

def verify_password(password: str, stored_dk: bytes, salt: bytes) -> bool:
    test = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS, dklen=KEY_SIZE)
    return hmac.compare_digest(test, stored_dk)

def compute_hmac(key: bytes, message: bytes) -> bytes:
    return hmac.new(key, message, hashlib.sha256).digest()

def secure_compare(a: bytes, b: bytes) -> bool:
    return hmac.compare_digest(a, b)

def generate_session_key() -> bytes:
    return secrets.token_bytes(KEY_SIZE)
