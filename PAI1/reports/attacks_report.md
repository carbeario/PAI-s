# Informe de Seguridad del Software

## Resumen
- 0 ataques fueron NO detectados y considerados **vulneraciones de seguridad**.
- 11 pruebas confirmaron que el sistema se comporta de manera **segura**.

---

## Detalle por tipo de ataque

### ✅ test_mac_validation / forged_hmac_attempt  
*2025-10-05T12:14:29.156990+00:00*
HMAC falsificado intentado: 9695b55501459c84a181f647cc217331a9716ee191427bf4af299f78a46628f6

No se detectaron alteraciones. **La seguridad se mantiene**.

### ✅ test_mac_validation / tampering  
*2025-10-05T12:14:29.156990+00:00*
Mensaje alterado. expected_hmac=5d15b03defe619c99954d31081542d01ad85942efc23adb9ba62e1d5de592455

No se detectaron alteraciones. **La seguridad se mantiene**.

### ✅ test_mac_validation / integrity_ok  
*2025-10-05T12:14:29.168959+00:00*
Mensaje original con HMAC correcto.

No se detectaron alteraciones. **La seguridad se mantiene**.

### ✅ test_mitm_attack / mitm_modification  
*2025-10-05T12:14:29.169908+00:00*
MITM modificó el payload; mac cambiado

**Extra:**

```json
{
  "expected_mac": "<REDACTED:64>",
  "observed_mac": "<REDACTED:64>",
  "session_id": "session-1234",
  "source": "simulated_mitm"
}
```

No se detectaron alteraciones. **La seguridad se mantiene**.

### ✅ test_mitm_attack / mitm_relay_session_mismatch  
*2025-10-05T12:14:29.169908+00:00*
MITM reenvió payload a distinta sesión; binding falla

**Extra:**

```json
{
  "original_session": "session-1234",
  "forwarded_session": "session-9999",
  "expected_mac": "<REDACTED:64>",
  "observed_mac": "<REDACTED:64>",
  "source": "simulated_mitm"
}
```

No se detectaron alteraciones. **La seguridad se mantiene**.

### ✅ test_replay_attack / replay_first  
*2025-10-05T12:14:29.173065+00:00*
first check: ok

**Extra:**

```json
{
  "nonce": "nonce-replay-1",
  "reason": "ok"
}
```

No se detectaron alteraciones. **La seguridad se mantiene**.

### ✅ test_replay_attack / replay_detected  
*2025-10-05T12:14:29.173065+00:00*
second check (replay): nonce_replayed

**Extra:**

```json
{
  "nonce": "nonce-replay-1",
  "reason": "nonce_replayed"
}
```

No se detectaron alteraciones. **La seguridad se mantiene**.

### ✅ test_replay_attack / timestamp_replay_or_stale  
*2025-10-05T12:14:29.174072+00:00*
timestamp check: timestamp_out_of_window

**Extra:**

```json
{
  "nonce": "nonce-old",
  "reason": "timestamp_out_of_window"
}
```

No se detectaron alteraciones. **La seguridad se mantiene**.

### ✅ test_secure_comparator / insecure_compare_used  
*2025-10-05T12:14:29.174072+00:00*
Resultado de insecure_compare (==) con mac vs fake

**Extra:**

```json
{
  "insecure_result": false
}
```

No se detectaron alteraciones. **La seguridad se mantiene**.

### ✅ test_secure_comparator / secure_compare_used  
*2025-10-05T12:14:29.175195+00:00*
Resultado de hmac.compare_digest con mac vs fake

**Extra:**

```json
{
  "secure_result": false
}
```

No se detectaron alteraciones. **La seguridad se mantiene**.

### ✅ test_secure_comparator / timing_demo  
*2025-10-05T12:14:29.175195+00:00*
timing demo avg_insecure=0.000001, avg_secure=0.000000

**Extra:**

```json
{
  "avg_insecure": 7.800001185387373e-07,
  "avg_secure": 3.0000010156072674e-07
}
```

No se detectaron alteraciones. **La seguridad se mantiene**.

