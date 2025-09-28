# tests/run_tests.py

import os
import sys
import unittest
import subprocess
from pathlib import Path

LOG_FILE = Path("tests/attacks.log")

def limpiar_logs():
    """Elimina el contenido del log antes de ejecutar los tests."""
    if LOG_FILE.exists():
        LOG_FILE.unlink()
        print(f"[INFO] Log limpiado: {LOG_FILE}")
    else:
        print(f"[INFO] No existía log, nada que limpiar.")

def ejecutar_tests():
    """Ejecuta los tests de unittest en la carpeta tests/."""
    print("[INFO] Ejecutando tests...")
    suite = unittest.defaultTestLoader.discover("tests", pattern="test_*.py")
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()

def generar_resumen():
    """Ejecuta el script de resumen tras los tests."""
    print("[INFO] Generando resumen de ataques...")
    subprocess.run([sys.executable, "scripts/summarize_attacks.py", str(LOG_FILE)])

def main():
    limpiar_logs()
    success = ejecutar_tests()
    generar_resumen()

    if not success:
        sys.exit(1)

if __name__ == "__main__":
    main()
