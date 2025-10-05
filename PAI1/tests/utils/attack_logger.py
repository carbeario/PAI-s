# utils/attack_logger.py
"""
Logger común: escribe un JSON por línea en ATTACK_LOG_FILE (JSONL).
Formato de cada entrada (compatible con tests):
 - timestamp: ISO 8601 UTC
 - test_name
 - attack_type
 - attack_detected (bool)
 - details
 - extra (dict)
Además añade pid, hostname, user y env.
"""
from datetime import datetime, timezone
import json
import os
import threading
import socket
import getpass

# Por defecto mantenemos el archivo de tests para compatibilidad
_DEFAULT_LOG_FILE = os.environ.get("ATTACK_LOG_FILE", "tests/attacks.log")
_ENV = os.environ.get("ENV", "test")
_lock = threading.Lock()

def _now_iso():
    return datetime.now(timezone.utc).isoformat()

def log_attack(test_name: str,
               attack_type: str,
               attack_detected: bool,
               details: str = "",
               extra: dict = None,
               source: str = None,
               session_id: str = None,
               message_id: str = None,
               log_file: str = None):
    """
    Append a structured JSON line to the log file atomically.
    Parámetros: match con tests/logger original; se añadió log_file para override.
    """
    _LOG_FILE = log_file or _DEFAULT_LOG_FILE

    base_extra = extra.copy() if extra else {}
    if source:
        base_extra["source"] = source
    if session_id:
        base_extra["session_id"] = session_id
    if message_id:
        base_extra["message_id"] = message_id

    entry = {
        "timestamp": _now_iso(),
        "test_name": test_name,
        "attack_type": attack_type,
        "attack_detected": bool(attack_detected),
        "details": details or "",
        "extra": base_extra,
        # autopopulated
        "env": _ENV,
        "pid": os.getpid(),
        "hostname": socket.gethostname(),
        "user": getpass.getuser()
    }
    line = json.dumps(entry, ensure_ascii=False)
    # ensure dir exists
    log_dir = os.path.dirname(_LOG_FILE)
    with _lock:
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)
        with open(_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")

def read_recent(limit: int = 200, log_file: str = None):
    """Leer últimas `limit` entradas (devuelve lista de dicts)."""
    _LOG_FILE = log_file or _DEFAULT_LOG_FILE
    if not os.path.exists(_LOG_FILE):
        return []
    with open(_LOG_FILE, "r", encoding="utf-8") as f:
        lines = f.readlines()[-limit:]
    return [json.loads(l) for l in lines]

# helper útil: agrupa por (test_name, attack_type) y clasifica
def summarize_events(limit: int = 1000, log_file: str = None):
    events = read_recent(limit, log_file=log_file)
    # return raw list for now; report generator will format
    return events
