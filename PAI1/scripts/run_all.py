
import os, sys, subprocess
from pathlib import Path
root = Path(__file__).resolve().parents[1]
os.chdir(root)
env = os.environ.copy()
env["PYTHONPATH"] = str(root)
print("[1/2] Ejecutando tests...")
r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"], env=env)
if r.returncode != 0:
    sys.exit(r.returncode)
print("[2/2] Generando informe...")
r2 = subprocess.run([sys.executable, "scripts/summarize_attacks.py"], env=env)
sys.exit(r2.returncode)
