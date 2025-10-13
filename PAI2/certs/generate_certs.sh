#!/usr/bin/env bash
# Genera una CA, un certificado de servidor y lo coloca en certs/
set -e
mkdir -p certs
# CA
openssl genrsa -out certs/ca.key 4096
openssl req -x509 -new -nodes -key certs/ca.key -sha256 -days 3650 -subj "/C=ES/ST=Madrid/L=Madrid/O=Universidad/OU=PAI2/CN=PAI2-CA" -out certs/ca.pem
# Servidor
openssl genrsa -out certs/server.key 4096
openssl req -new -key certs/server.key -subj "/C=ES/ST=Madrid/L=Madrid/O=Universidad/OU=PAI2/CN=localhost" -out certs/server.csr
openssl x509 -req -in certs/server.csr -CA certs/ca.pem -CAkey certs/ca.key -CAcreateserial -out certs/server.crt -days 3650 -sha256
cat certs/server.key certs/server.crt > certs/server.pem
# CA y server listo
echo "Certificados generados en ./certs (server.pem, ca.pem). Para producción usa CA adecuada."