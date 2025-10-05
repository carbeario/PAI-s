# tests/run_tests.py
#!/usr/bin/env python3
# run_tests.py
"""
Script unificado para:
  - limpiar el JSONL de ataques,
  - ejecutar los tests (unittest discover) con PYTHONPATH al root,
  - generar el informe llamando a scripts/summarize_attacks.py.
Uso: ./run_tests.py
Opciones:
  - exportar ATTACK_LOG_FILE para cambiar la ruta del log (por defecto tests/attacks.log)
"""
import os
import sys
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)

LOG_FILE = Path(os.environ.get("ATTACK_LOG_FILE", "tests/attacks.log"))
PYTHON = sys.executable

def limpiar_logs():
    """Elimina el fichero de log de ataques (JSONL) si existe."""
    if LOG_FILE.exists():
        try:
            LOG_FILE.unlink()
            print(f"[INFO] Log limpiado: {LOG_FILE}")
        except Exception as e:
            print(f"[WARN] No se pudo eliminar {LOG_FILE}: {e}")
    else:
        print(f"[INFO] No existía log ({LOG_FILE}), nada que limpiar.")

def ejecutar_tests():
    """Ejecuta unittest discover sobre tests/ y devuelve el returncode."""
    env = os.environ.copy()
    # Aseguramos que el paquete del proyecto esté en PYTHONPATH
    env["PYTHONPATH"] = str(ROOT)
    cmd = [PYTHON, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"]
    print(f"[INFO] Ejecutando tests: {' '.join(cmd)}")
    r = subprocess.run(cmd, env=env)
    return r.returncode

def generar_resumen():
    """Llama al script de resumen pasándole la ruta del log."""
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT)
    log_arg = str(LOG_FILE)
    cmd = [PYTHON, "scripts/summarize_attacks.py", log_arg]
    print(f"[INFO] Generando resumen: {' '.join(cmd)}")
    r = subprocess.run(cmd, env=env)
    return r.returncode

def main():
    limpiar_logs()
    rc_tests = ejecutar_tests()
    rc_report = generar_resumen()

    if rc_tests != 0:
        print(f"[ERROR] Tests fallaron (exit {rc_tests}). Revisa la salida anterior.")
        sys.exit(rc_tests)
    if rc_report != 0:
        print(f"[ERROR] Generación de informe falló (exit {rc_report}).")
        sys.exit(rc_report)
    print("[OK] Tests e informe finalizados correctamente.")

if __name__ == "__main__":
    main()
