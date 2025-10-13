import sys
from pathlib import Path
# Añadir el directorio raíz al path para poder importar módulos del servidor
ROOT_DIR = Path(__file__).parent.parent.resolve()
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from server.modules import auth, storage

# --- Lista de usuarios a precargar ---
# Formato: (username, password)
PREEXISTING_USERS = [
    ("user001", "Password-A1"),
    ("user002", "Password-B2"),
    ("admin", "AdminSecurePass123!"),
    ("testuser", "Test1234")
]

def seed():
    """
    Inicializa la base de datos y añade los usuarios preexistentes
    si no han sido registrados previamente.
    """
    print("Inicializando la base de datos...")
    try:
        storage.init_db()
        print("Base de datos lista.")
    except Exception as e:
        print(f"Error al inicializar la base de datos: {e}")
        return

    print("\nComprobando y registrando usuarios preexistentes...")
    users_added = 0
    for username, password in PREEXISTING_USERS:
        # Verificar si el usuario ya existe
        if storage.get_user(username):
            print(f"- El usuario '{username}' ya existe. Omitiendo.")
        else:
            # Registrar al nuevo usuario
            if auth.register(username, password):
                print(f"+ Usuario '{username}' registrado con éxito.")
                users_added += 1
            else:
                # Esto no debería ocurrir si get_user devolvió None, pero es una salvaguarda
                print(f"! Error inesperado al registrar a '{username}'.")
    
    print(f"\nProceso completado. Se han añadido {users_added} nuevos usuarios.")

if __name__ == "__main__":
    seed()