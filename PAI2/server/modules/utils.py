import hashlib
import os
import time

def hash_password(password: str, salt: str) -> str:
    """Devuelve SHA-256(password + salt)"""
    return hashlib.sha256((salt + password).encode('utf-8')).hexdigest()

def generate_salt(length: int = 16) -> str:
    """Genera un salt aleatorio"""
    return os.urandom(length).hex()

def current_timestamp() -> str:
    """Devuelve timestamp en formato legible"""
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
