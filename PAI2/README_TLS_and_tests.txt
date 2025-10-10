PAI2 - TLS / Load testing additions
==================================

He añadido/actualizado los siguientes ficheros:
  - server/server_ssl.py    (servidor que fuerza TLS 1.3 y ciphers recomendadas)
  - client/modules/client_utils.py  (cliente que valida cert y fuerza TLS 1.3)
  - tests/load_test.py     (prueba de carga para ~300 clientes)
  - tests/vpn_perf_compare.py (comparación RTT con/ sin VPN)

IMPORTANTE: Debes generar certificados para pruebas y colocarlos en la carpeta 'certs/' en la raíz del proyecto:
  - certs/cert.pem
  - certs/key.pem

Ejemplo de generación de certificado self-signed (en entorno Unix / con OpenSSL instalado):
  openssl req -x509 -newkey rsa:3072 -nodes -keyout certs/key.pem -out certs/cert.pem -days 365 -subj "/CN=mi-servidor"

Recomendaciones:
 - Ejecuta el servidor: python -m server.server_ssl  (desde la raíz del proyecto)
 - Ejecuta la prueba de carga desde otra máquina o desde la misma: python tests/load_test.py
 - Para análisis de tráfico usa tshark/tcpdump y verifica que ves "Application Data" y no texto plano.
 - Para medir rendimiento con/ sin VPN usa iperf3 y/o tests/vpn_perf_compare.py

Si quieres que incluya certificados de prueba auto-generados dentro del zip (no recomendado para producción), dímelo y los incluiré.