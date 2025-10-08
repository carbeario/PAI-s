import time
from .storage import get_user, add_user, update_failed_attempts
from .utils import hash_password, generate_salt

MAX_ATTEMPTS = 5
LOCK_TIME = 60  # segundos

def register(username: str, password: str) -> bool:
    """Registra un usuario nuevo"""
    if get_user(username):
        return False  # usuario ya existe
    salt = generate_salt()
    password_hash = hash_password(password, salt)
    add_user(username, password_hash, salt)
    return True

def login(username: str, password: str) -> bool:
    """Valida login de usuario y aplica bloqueo si hay demasiados intentos fallidos"""
    user = get_user(username)
    if not user:
        return False
    _, _, password_hash, salt, failed_attempts, lock_until = user
    now = time.time()
    if lock_until > now:
        return False  # usuario bloqueado temporalmente

    if hash_password(password, salt) == password_hash:
        update_failed_attempts(username, 0, 0)
        return True
    else:
        failed_attempts += 1
        new_lock = 0
        if failed_attempts >= MAX_ATTEMPTS:
            new_lock = now + LOCK_TIME
            failed_attempts = 0
        update_failed_attempts(username, failed_attempts, new_lock)
        return False
