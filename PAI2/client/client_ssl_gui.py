import tkinter as tk
from tkinter import messagebox
import socket
from .modules import client_utils

class SSLClientGUI:
    def __init__(self, master):
        self.master = master
        master.title("PAI2 - Cliente SSL")
        master.geometry("450x500")
        
        self.conn = None
        self.logged_in = False

        # --- Frames ---
        connection_frame = tk.Frame(master, padx=10, pady=10)
        connection_frame.pack(fill="x")
        
        auth_frame = tk.LabelFrame(master, text="Autenticación", padx=10, pady=10)
        auth_frame.pack(fill="x", padx=10, pady=5)
        
        message_frame = tk.LabelFrame(master, text="Mensajería", padx=10, pady=10)
        message_frame.pack(fill="x", padx=10, pady=5)
        
        log_frame = tk.LabelFrame(master, text="Log de comunicación", padx=10, pady=10)
        log_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # --- Conexión ---
        self.connect_button = tk.Button(connection_frame, text="Conectar al Servidor", command=self.connect_to_server)
        self.connect_button.pack(side="left", padx=5)
        self.connection_status = tk.Label(connection_frame, text="Estado: Desconectado", fg="red")
        self.connection_status.pack(side="left")

        # --- Autenticación ---
        tk.Label(auth_frame, text="Usuario:").grid(row=0, column=0, sticky="w")
        self.username_entry = tk.Entry(auth_frame, width=30)
        self.username_entry.grid(row=0, column=1, pady=2, columnspan=2)
        tk.Label(auth_frame, text="Contraseña:").grid(row=1, column=0, sticky="w")
        self.password_entry = tk.Entry(auth_frame, show="*", width=30)
        self.password_entry.grid(row=1, column=1, pady=2, columnspan=2)
        
        self.register_button = tk.Button(auth_frame, text="Registrar", command=lambda: self.authenticate("REGISTER"))
        self.register_button.grid(row=2, column=0, pady=10, sticky="ew")
        self.login_button = tk.Button(auth_frame, text="Login", command=lambda: self.authenticate("LOGIN"))
        self.login_button.grid(row=2, column=1, pady=10, sticky="ew")
        # AÑADIDO: Botón para cerrar sesión
        self.logout_button = tk.Button(auth_frame, text="Cerrar Sesión", command=self.logout)
        self.logout_button.grid(row=2, column=2, pady=10, padx=5, sticky="ew")

        # --- Mensajes ---
        tk.Label(message_frame, text="Mensaje (máx 144 chars):").pack(anchor="w")
        self.message_entry = tk.Entry(message_frame, width=50)
        self.message_entry.pack(fill="x", pady=2)
        self.send_button = tk.Button(message_frame, text="Enviar Mensaje", command=self.send_message)
        self.send_button.pack(pady=5)

        # --- Log ---
        self.log_text = tk.Text(log_frame, height=10, state=tk.DISABLED)
        self.log_text.pack(fill="both", expand=True)

        self.update_gui_state()
        master.protocol("WM_DELETE_WINDOW", self.on_closing)

    def connect_to_server(self):
        try:
            self.conn = client_utils.connect_ssl()
            self.connection_status.config(text="Estado: Conectado", fg="green")
            
            self.logged_in = False
            self.update_gui_state()
            self.log_event("Conectado al servidor con éxito.", "INFO")
        except Exception as e:
            messagebox.showerror("Error de Conexión", f"No se pudo conectar al servidor:\n{e}")


    def authenticate(self, action: str):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        # CAMBIO: Mostrar una advertencia si los campos están vacíos
        if not username or not password:
            messagebox.showwarning("Campos incompletos", "Por favor, introduce el nombre de usuario y la contraseña.")
            return
        
        command = f"{action} {username}|{password}"
        response = self.send_command(command)
    
        if response:
            self.log_event(f"Respuesta: {response}", "SERVER")
            if response.startswith("OK"):
                messagebox.showinfo("Éxito", response)
                if action == "LOGIN": self.logged_in = True
            else: messagebox.showerror("Error", response)
        self.update_gui_state()

        # AÑADIDO: Función para manejar el logout
    def logout(self):
        response = self.send_command("LOGOUT")
        if response and response.startswith("OK"):
            self.log_event("Sesión cerrada con éxito.", "INFO")
            self.logged_in = False
            messagebox.showinfo("Sesión Cerrada", "Has cerrado la sesión correctamente.")
        elif response:
             messagebox.showerror("Error", response)
        self.update_gui_state()

    def send_message(self):
        text = self.message_entry.get().strip()[:144]
        if not text: return
        response = self.send_command(f"MSG {text}")
        if response:
            self.log_event(f"Respuesta: {response}", "SERVER")
            if response.startswith("OK"): self.message_entry.delete(0, tk.END)
            else: messagebox.showerror("Error", response)

    def send_command(self, command: str) -> str:
        if not self.conn:
            messagebox.showerror("Sin conexión", "No estás conectado.")
            return ""
        try:
            self.log_event(f"Enviando: {command.split(' ')[0]}...", "CLIENT")
            self.conn.sendall(command.encode('utf-8'))
            return self.conn.recv(4096).decode('utf-8')
        except (ConnectionResetError, BrokenPipeError):
            self.log_event("Conexión perdida.", "ERROR")
            messagebox.showerror("Conexión Perdida", "Se ha perdido la conexión con el servidor.")
            self.conn = None
            self.logged_in = False
            self.update_gui_state()
            return ""


    def log_event(self, text, source):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, f"[{source}] {text}\n")
        
        self.log_text.config(state=tk.DISABLED)
        
    def update_gui_state(self):
        is_connected = self.conn is not None
        self.connect_button.config(state=tk.DISABLED if is_connected else tk.NORMAL)
        self.register_button.config(state=tk.NORMAL if is_connected and not self.logged_in else tk.DISABLED)
        self.login_button.config(state=tk.NORMAL if is_connected and not self.logged_in else tk.DISABLED)
        self.logout_button.config(state=tk.NORMAL if self.logged_in else tk.DISABLED)
        self.username_entry.config(state=tk.NORMAL if is_connected and not self.logged_in else tk.DISABLED)
        self.password_entry.config(state=tk.NORMAL if is_connected and not self.logged_in else tk.DISABLED)
        self.message_entry.config(state=tk.NORMAL if self.logged_in else tk.DISABLED)
        self.send_button.config(state=tk.NORMAL if self.logged_in else tk.DISABLED)
        if not is_connected: self.connection_status.config(text="Estado: Desconectado", fg="red")

    def on_closing(self):
        if self.conn:
            try: self.conn.close()
            except Exception: pass
        self.master.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    # Para poder ejecutarlo directamente, asumimos una estructura de carpetas
    from pathlib import Path
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent.parent.resolve()))
    from client.modules import client_utils
    app = SSLClientGUI(root)
    root.mainloop()