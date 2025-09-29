Resumen de cambios realizados en el proyecto PAI1
====================================================

1. Objetivo general
-------------------
Se han implementado los mecanismos mínimos necesarios para que tu proyecto cliente-servidor con sockets funcione correctamente y cumpla con los requisitos básicos de seguridad: registro de usuarios, almacenamiento seguro de credenciales, autenticación, registro de transacciones y verificación contra ataques de replay y canal lateral.

2. Cambios principales
----------------------
- **server/security.py** (nuevo/implementado):
  * Función `hash_password(password)` con PBKDF2-HMAC-SHA256 (200000 iteraciones) y salt aleatorio (16 bytes).
  * Función `verify_password(password, stored_dk, salt)` con `hmac.compare_digest` (protección contra ataques de tiempo).
  * Funciones auxiliares: `compute_hmac`, `secure_compare`, `generate_session_key`.
  * Estas utilidades permiten aplicar MACs y claves seguras en el futuro sin reestructurar el proyecto.

- **server/database.py** (implementado/completado):
  * Creación de tablas `usuarios` y `transacciones`.
  * Funciones `crear_tablas`, `inicializar_con_datos`.
  * Función `registrar_usuario(username, password)` con hash + salt seguros.
  * Función `verificar_usuario(username, password)` usando verificación segura.
  * Función `registrar_transaccion` con almacenamiento de NONCE único → evita ataques de replay.
  * Función `obtener_transacciones` para recuperar las transacciones de un usuario.
  * Columnas adicionales (`nonce`, `mac`, `key_size`) preparadas para MACs e integridad.

- **server/serversocket.py** y **client/client_gui.py**:
  * No se han modificado. Se mantienen las interfaces y comandos de texto plano originales para no romper compatibilidad.

3. Funcionalidad verificada
----------------------------
- Registro de usuarios (con validación de duplicados).
- Login con comprobación de hash almacenado.
- Registro de transacciones (nonce único).
- Consulta de transacciones.
- Probado flujo completo: REGISTRO → LOGIN → TRANSACCION → VER_TRANSACCIONES.

4. Cómo afecta al proyecto
--------------------------
- Ahora las contraseñas ya no se guardan en texto plano, sino en forma de hash derivado con PBKDF2 + salt → más seguro.
- El sistema rechaza replays de transacciones porque exige que el nonce sea único → evita duplicados maliciosos.
- La base de datos ahora tiene estructura coherente para almacenar usuarios y transacciones con seguridad mínima.
- El protocolo de cliente-servidor sigue siendo el mismo (texto plano con comandos), por lo que tu GUI y tu servidor funcionan como antes pero con seguridad añadida en el backend.

5. Limitaciones actuales y mejoras posibles
-------------------------------------------
- Actualmente la comunicación sigue siendo en texto plano → vulnerable a ataques MITM.
- Para proteger completamente la integridad/confidencialidad se recomienda:
  1. **Opción rápida**: Usar TLS (wrapping de sockets con SSL).
  2. **Opción académica**: Implementar intercambio de claves (ECDH) y añadir HMAC a cada mensaje con NONCE/TIMESTAMP.
- Las funciones de seguridad necesarias para implementar MACs ya están listas, por lo que ampliar el protocolo es sencillo.
- Recomendación: en un entorno real, usar TLS con certificados.

6. Conclusión
-------------
Con los cambios realizados:
- El servidor y cliente ya funcionan correctamente en registro/login/transacciones.
- Las credenciales están protegidas con hash + salt seguros.
- Se mitigan ataques de replay y canal lateral básicos.
- Se deja preparado el terreno para añadir MACs y cifrado si se desea reforzar aún más la seguridad.
