# Informe de Seguridad del Software

## Resumen
- 5 ataques fueron detectados y considerados **vulneraciones de seguridad**.
- 6 pruebas confirmaron que el sistema se comporta de manera **segura**.

---

## Detalle por tipo de ataque

### ✅ test_mac_validation / forged_hmac_attempt
HMAC falsificado intentado: 391f80e736e6b7efacc8eee459221852376e56d2c746473aee8ebd5f6afab382

No se detectaron alteraciones. **La seguridad se mantiene**.

### ❌ test_mac_validation / tampering
Mensaje alterado. expected_hmac=5d15b03defe619c99954d31081542d01ad85942efc23adb9ba62e1d5de592455

El ataque fue detectado → **la seguridad fue vulnerada**.

### ✅ test_mac_validation / integrity_ok
Mensaje original con HMAC correcto.

No se detectaron alteraciones. **La seguridad se mantiene**.

### ❌ test_mitm_attack / mitm_modification
MITM modificó el payload; mac cambiado

El ataque fue detectado → **la seguridad fue vulnerada**.

### ❌ test_mitm_attack / mitm_relay_session_mismatch
MITM reenvió payload a distinta sesión; binding falla

El ataque fue detectado → **la seguridad fue vulnerada**.

### ✅ test_replay_attack / replay_first
first check: ok

No se detectaron alteraciones. **La seguridad se mantiene**.

### ❌ test_replay_attack / replay_detected
second check (replay): nonce_replayed

El ataque fue detectado → **la seguridad fue vulnerada**.

### ❌ test_replay_attack / timestamp_replay_or_stale
timestamp check: timestamp_out_of_window

El ataque fue detectado → **la seguridad fue vulnerada**.

### ✅ test_secure_comparator / insecure_compare_used
Resultado de insecure_compare (==) con mac vs fake

No se detectaron alteraciones. **La seguridad se mantiene**.

### ✅ test_secure_comparator / secure_compare_used
Resultado de hmac.compare_digest con mac vs fake

No se detectaron alteraciones. **La seguridad se mantiene**.

### ✅ test_secure_comparator / timing_demo
timing demo avg_insecure=0.000001, avg_secure=0.000000

No se detectaron alteraciones. **La seguridad se mantiene**.

