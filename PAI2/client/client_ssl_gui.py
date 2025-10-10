import tkinter as tk
from tkinter import messagebox
from client.modules import client_utils

class SSLClientGUI:
    def __init__(self, master):
        self.master = master
        master.title("PAI2 - Cliente SSL")
        master.geometry("450x450")
        
        self.conn = None
        self.logged_in = False

        # --- Frames para organizar la GUI ---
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
        self.connect_button.pack()
        self.connection_status = tk.Label(connection_frame, text="Estado: Desconectado", fg="red")
        self.connection_status.pack()

        # --- Autenticación ---
        tk.Label(auth_frame, text="Usuario:").grid(row=0, column=0, sticky="w")
        self.username_entry = tk.Entry(auth_frame, width=30)
        self.username_entry.grid(row=0, column=1, pady=2)

        tk.Label(auth_frame, text="Contraseña:").grid(row=1, column=0, sticky="w")
        self.password_entry = tk.Entry(auth_frame, show="*", width=30)
        self.password_entry.grid(row=1, column=1, pady=2)
        
        self.register_button = tk.Button(auth_frame, text="Registrar", command=lambda: self.authenticate("REGISTER"), state=tk.DISABLED)
        self.register_button.grid(row=2, column=0, pady=10)
        
        self.login_button = tk.Button(auth_frame, text="Login", command=lambda: self.authenticate("LOGIN"), state=tk.DISABLED)
        self.login_button.grid(row=2, column=1, pady=10)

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
            self.connect_button.config(state=tk.DISABLED)
            self.logged_in = False
            self.update_gui_state()
            self.log_event("Conectado al servidor con éxito.", "INFO")
        except Exception as e:
            messagebox.showerror("Error de Conexión", f"No se pudo conectar al servidor:\n{e}")
            self.log_event(f"Fallo de conexión: {e}", "ERROR")

    def authenticate(self, action: str):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        if not username or not password:
            messagebox.showwarning("Datos incompletos", "El usuario y la contraseña no pueden estar vacíos.")
            return

        command = f"{action} {username}|{password}"
        response = self.send_command(command)
        
        if response:
            self.log_event(f"Respuesta del servidor: {response}", "SERVER")
            if response.startswith("OK"):
                messagebox.showinfo("Éxito", response)
                if action == "LOGIN":
                    self.logged_in = True
                    self.username_entry.config(state=tk.DISABLED)
                    self.password_entry.config(state=tk.DISABLED)
            else:
                messagebox.showerror("Error de Autenticación", response)
                self.logged_in = False
        
        self.update_gui_state()

    def send_message(self):
        text = self.message_entry.get().strip()[:144]
        if not text:
            messagebox.showwarning("Mensaje vacío", "No se puede enviar un mensaje vacío.")
            return
            
        command = f"MSG {text}"
        response = self.send_command(command)
        
        if response:
            self.log_event(f"Respuesta del servidor: {response}", "SERVER")
            if response.startswith("OK"):
                self.message_entry.delete(0, tk.END)
            else:
                messagebox.showerror("Error de Envío", response)

    def send_command(self, command: str) -> str:
        if not self.conn:
            messagebox.showerror("Sin conexión", "No estás conectado al servidor.")
            return ""
        try:
            self.log_event(f"Enviando: {command.split(' ')[0]} ...", "CLIENT")
            self.conn.sendall(command.encode('utf-8'))
            response = self.conn.recv(4096).decode('utf-8')
            return response
        except (ConnectionResetError, BrokenPipeError) as e:
            self.log_event(f"Conexión perdida con el servidor: {e}", "ERROR")
            messagebox.showerror("Conexión Perdida", "Se ha perdido la conexión con el servidor.")
            self.conn = None
            self.logged_in = False
            self.update_gui_state()
            return ""
        except Exception as e:
            self.log_event(f"Error de comunicación: {e}", "ERROR")
            messagebox.showerror("Error", f"Ha ocurrido un error:\n{e}")
            return ""

    def log_event(self, text, source):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, f"[{source}] {text}\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
        
    def update_gui_state(self):
        is_connected = self.conn is not None
        
        self.register_button.config(state=tk.NORMAL if is_connected and not self.logged_in else tk.DISABLED)
        self.login_button.config(state=tk.NORMAL if is_connected and not self.logged_in else tk.DISABLED)
        
        self.message_entry.config(state=tk.NORMAL if self.logged_in else tk.DISABLED)
        self.send_button.config(state=tk.NORMAL if self.logged_in else tk.DISABLED)
        
        if not is_connected:
            self.connection_status.config(text="Estado: Desconectado", fg="red")
            self.connect_button.config(state=tk.NORMAL)
            self.username_entry.config(state=tk.NORMAL)
            self.password_entry.config(state=tk.NORMAL)
            self.username_entry.delete(0, tk.END)
            self.password_entry.delete(0, tk.END)

    def on_closing(self):
        if self.conn:
            try:
                self.conn.shutdown(socket.SHUT_RDWR)
                self.conn.close()
            except Exception:
                pass
        self.master.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = SSLClientGUI(root)
    root.mainloop()