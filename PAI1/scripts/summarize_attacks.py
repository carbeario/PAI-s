#!/usr/bin/env python3
# scripts/summarize_attacks.py

import json
from pathlib import Path

LOG_FILE = Path("tests/attacks.log")
REPORT_DIR = Path("reports")
REPORT_FILE = REPORT_DIR / "attacks_report.md"

# Tipos de ataque que implican vulneración de seguridad
VULNERATED = {
    "forged_hmac",
    "tampering",
    "mitm_modification",
    "mitm_relay_session_mismatch",
    "timestamp_replay_or_stale",
    "replay_detected",
}

def generar_informe():
    REPORT_DIR.mkdir(exist_ok=True)
    rows = []
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        for line in f:
            rows.append(json.loads(line))

    contenido = ["# Informe de Seguridad del Software\n\n"]

    vulnerados = sum(1 for r in rows if r.get("attack_type") in VULNERATED and r.get("attack_detected") is True)
    seguros = len(rows) - vulnerados

    contenido.append("## Resumen\n")
    contenido.append(f"- {vulnerados} ataques fueron detectados y considerados **vulneraciones de seguridad**.\n")
    contenido.append(f"- {seguros} pruebas confirmaron que el sistema se comporta de manera **segura**.\n\n")
    contenido.append("---\n\n")
    contenido.append("## Detalle por tipo de ataque\n\n")

    for r in rows:
        test = r.get("test_name", "desconocido")
        tipo = r.get("attack_type", "desconocido")
        detected = r.get("attack_detected", False)
        details = r.get("details", "")

        if tipo in VULNERATED and detected:
            icono = "❌"
            conclusion = "El ataque fue detectado → **la seguridad fue vulnerada**."
        else:
            icono = "✅"
            conclusion = "No se detectaron alteraciones. **La seguridad se mantiene**."

        contenido.append(f"### {icono} {test} / {tipo}\n")
        contenido.append(f"{details}\n\n")
        contenido.append(f"{conclusion}\n\n")

    REPORT_FILE.write_text("".join(contenido), encoding="utf-8")

if __name__ == "__main__":
    generar_informe()
