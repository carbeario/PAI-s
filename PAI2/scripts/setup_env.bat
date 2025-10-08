@echo off
echo Creando entorno virtual...
python -m venv venv
call venv\Scripts\activate

echo Instalando dependencias...
pip install --upgrade pip
pip install -r requirements.txt

echo Generando certificados...
call certs\gen_certs.bat

echo Entorno preparado correctamente.
pause