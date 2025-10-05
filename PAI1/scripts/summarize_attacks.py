#!/usr/bin/env python3
# scripts/summarize_attacks.py
"""
Genera un informe Markdown a partir de un JSONL de ataques (tests/attacks.log por defecto).

Comportamiento clave:
 - Si attack_detected == True => interpretamos que la defensa funcionó -> Seguridad mantenida (✅).
 - Si attack_detected == False => la defensa NO detectó el ataque -> Vulneración (❌).
 - Redacta campos sensibles en 'extra' (por ejemplo session_key, mac).
"""

import json
import sys
from pathlib import Path
from datetime import datetime
import os

# default locations
DEFAULT_LOG = Path("tests/attacks.log")
REPORT_DIR = Path("reports")
REPORT_FILE = REPORT_DIR / "attacks_report.md"

# campos dentro de extra que no queremos volcar en el informe (por privacidad)
SENSITIVE_EXTRA_KEYS = {"session_key", "session_key_hex", "expected_mac", "observed_mac", "key"}

def redact_extra(extra: dict) -> dict:
    """Devuelve copia de extra con campos sensibles redacted/truncados."""
    if not isinstance(extra, dict):
        return {}
    out = {}
    for k, v in extra.items():
        if k in SENSITIVE_EXTRA_KEYS:
            try:
                s = str(v)
                out[k] = f"<REDACTED:{len(s)}>"
            except Exception:
                out[k] = "<REDACTED>"
        else:
            out[k] = v
    return out

def load_events(log_path: Path):
    if not log_path.exists():
        print(f"[WARN] No existe el log de ataques en {log_path}. Generando informe vacío.")
        return []
    events = []
    with log_path.open("r", encoding="utf-8") as f:
        for i, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                print(f"[WARN] Línea {i} en {log_path} no es JSON válido — se ignora.")
    return events

def generate_markdown(events):
    lines = []
    lines.append("# Informe de Seguridad del Software\n\n")
    total = len(events)
    # ahora vulneración = attack_detected == False
    vulnerados = sum(1 for e in events if (e.get("attack_detected") is False))
    seguros = total - vulnerados

    lines.append("## Resumen\n")
    lines.append(f"- {vulnerados} ataques fueron NO detectados y considerados **vulneraciones de seguridad**.\n")
    lines.append(f"- {seguros} pruebas confirmaron que el sistema se comporta de manera **segura**.\n\n")
    lines.append("---\n\n")
    lines.append("## Detalle por tipo de ataque\n\n")

    for e in events:
        test = e.get("test_name", "desconocido")
        tipo = e.get("attack_type", "desconocido")
        detected = e.get("attack_detected", False)
        details = e.get("details", "") or ""
        timestamp = e.get("timestamp")
        extra = redact_extra(e.get("extra", {}))

        # Interpretación inversa: detected True -> seguridad mantenida
        if detected:
            icono = "✅"
            conclusion = "No se detectaron alteraciones. **La seguridad se mantiene**."
        else:
            icono = "❌"
            conclusion = "El ataque fue NO detectado → **la seguridad fue vulnerada**."

        # Header with optional timestamp
        if timestamp:
            try:
                # preserve original format (best effort)
                header_ts = timestamp
                lines.append(f"### {icono} {test} / {tipo}  \n*{header_ts}*\n")
            except Exception:
                lines.append(f"### {icono} {test} / {tipo}\n")
        else:
            lines.append(f"### {icono} {test} / {tipo}\n")

        # details
        if details:
            lines.append(f"{details}\n\n")

        # extra (pretty)
        if extra:
            try:
                extra_json = json.dumps(extra, ensure_ascii=False, indent=2)
            except Exception:
                extra_json = str(extra)
            lines.append("**Extra:**\n\n```json\n")
            lines.append(extra_json + "\n")
            lines.append("```\n\n")

        lines.append(f"{conclusion}\n\n")

    return "".join(lines)

def main():
    # determine log path: CLI arg > ENV > default
    if len(sys.argv) > 1:
        log_path = Path(sys.argv[1])
    else:
        log_path = Path(os.environ.get("ATTACK_LOG_FILE", DEFAULT_LOG))

    events = load_events(log_path)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    md = generate_markdown(events)
    REPORT_FILE.write_text(md, encoding="utf-8")
    print(f"[OK] Informe generado en {REPORT_FILE} (leído: {log_path})")

if __name__ == "__main__":
    main()
