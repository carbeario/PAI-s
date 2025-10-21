# auth.py
import time
from typing import Tuple
from .storage import get_user, add_user, update_failed_attempts
from .utils import hash_password, generate_salt

MAX_ATTEMPTS = 5
LOCK_TIME = 60  # segundos

def register(username: str, password: str) -> bool:
    """Registra un usuario nuevo."""
    if get_user(username):
        return False  # El usuario ya existe
    salt = generate_salt()
    password_hash = hash_password(password, salt)
    add_user(username, password_hash, salt)
    return True

def login(username: str, password: str) -> Tuple[str, str]:
    """
    Valida el login de un usuario.
    Devuelve una tupla con el estado y un mensaje para el cliente.
    Estados: SUCCESS, FAILED, LOCKED
    """
    user_data = get_user(username)
    if not user_data:
        return "FAILED", "ERROR Invalid credentials or user does not exist"
    
    # user_data es una tupla: (id, username, password_hash, salt, failed_attempts, lock_until, message_count)
    
    # --- MODIFICACIÓN ---
    # Añadimos ', _' al final para desempaquetar la columna message_count (que no usamos aquí)
    user_id, _, password_hash_db, salt, failed_attempts, lock_until, _ = user_data
    # --- FIN MODIFICACIÓN ---
    
    now = time.time()
    if lock_until > now:
        remaining = int(lock_until - now)
        return "LOCKED", f"ERROR Account locked. Try again in {remaining} seconds."

    if hash_password(password, salt) == password_hash_db:
        if failed_attempts > 0:
            update_failed_attempts(username, 0, 0) # Reiniciar intentos en login exitoso
        return "SUCCESS", "Login successful"
    else:
        failed_attempts += 1
        new_lock_until = 0
        message = "ERROR Invalid credentials or user does not exist"
        
        if failed_attempts >= MAX_ATTEMPTS:
            new_lock_until = now + LOCK_TIME
            failed_attempts = 0 # Se reinicia tras el bloqueo
            message = f"ERROR Too many failed attempts. Account locked for {LOCK_TIME} seconds."
            
        update_failed_attempts(username, failed_attempts, new_lock_until)
        return "FAILED", message