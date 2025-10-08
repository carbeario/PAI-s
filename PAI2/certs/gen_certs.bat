@echo off
setlocal
set OPENSSL_BIN="C:\Program Files\OpenSSL-Win64\bin\openssl.exe"

if not exist "%~dp0" mkdir "%~dp0"

echo Generando certificado autofirmado (CN=localhost)...
%OPENSSL_BIN% req -x509 -nodes -days 3650 -newkey rsa:4096 ^
-keyout "%~dp0key.pem" -out "%~dp0cert.pem" ^
-subj "/CN=localhost"

if exist "%~dp0cert.pem" (
  echo Certificados generados correctamente en la carpeta certs\
) else (
  echo ERROR: No se pudo generar el certificado.
)
pause
