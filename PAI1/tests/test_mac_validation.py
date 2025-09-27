import hmac
import hashlib
import unittest

# La clave secreta debe ser conocida solo por el emisor y el receptor.
SECRET_KEY = b"una_clave_secreta_fuerte_y_compartida"

def generar_hmac(message_bytes, key):
    """Genera un HMAC (SHA256) a partir de un mensaje en bytes."""
    # El mensaje y la clave deben ser bytes
    return hmac.new(key, message_bytes, hashlib.sha256).hexdigest()

def validador_hmac(message_received, expected_hmac, key):
    """
    Recalcula el HMAC y lo compara de forma segura con el HMAC esperado.
    """
    # 1. El mensaje debe estar en formato bytes para el cálculo
    message_bytes = message_received.encode('utf-8')
    
    # 2. Recalcular el HMAC
    calculated_hmac = generar_hmac(message_bytes, key)
    
    # 3. Comparación segura (anti-timing attack)
    return hmac.compare_digest(calculated_hmac, expected_hmac)

# --- Test de Validación HMAC ---
print("\n--- Test de Validación de HMAC (SHA256) ---")

message = "Este es el mensaje original."
# Simular la generación del HMAC por el emisor
hmac_original = generar_hmac(message.encode('utf-8'), SECRET_KEY)
open('registro_hmac.txt', 'a+').write('Prueba: ')

# Caso 1: Mensaje y HMAC son correctos
print(f"Mensaje correcto: {validador_hmac(message, hmac_original, SECRET_KEY)} (Verdadero)")
lineaRegistro1=str(validador_hmac(message, hmac_original, SECRET_KEY))
open('registro_hmac.txt', 'a').write(lineaRegistro1+' ')
# Caso 2: El mensaje ha sido alterado
altered_message = "Este es el mensaje modificado."

lineaRegistro2=str(validador_hmac(altered_message, hmac_original, SECRET_KEY))
print(f"Mensaje alterado: {validador_hmac(altered_message, hmac_original, SECRET_KEY)} (Falso)")
open('registro_hmac.txt', 'a').write(lineaRegistro2+' ')

# Caso 3: El HMAC ha sido falsificado (el mensaje es el original, pero el HMAC es incorrecto)
fake_hmac = 'a' + hmac_original[1:] 
print(f"HMAC falsificado: {validador_hmac(message, fake_hmac, SECRET_KEY)} (Falso)")
lineaRegistro3=str(validador_hmac(message, fake_hmac, SECRET_KEY))
open('registro_hmac.txt', 'a').write(lineaRegistro3+' ')
open('registro_hmac.txt', 'a').write("\n")


