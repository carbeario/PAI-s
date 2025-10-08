import tkinter as tk
from tkinter import messagebox
from modules import client_utils

class SSLClientGUI:
    def __init__(self, master):
        self.master = master
        master.title("PAI2 - Cliente SSL Road Warrior")
        master.geometry("400x400")

        # Conexión SSL
        try:
            self.conn = client_utils.connect_ssl()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo conectar al servidor:\n{e}")
            master.destroy()
            return

        # Labels y entradas
        tk.Label(master, text="Usuario:").pack()
        self.username_entry = tk.Entry(master)
        self.username_entry.pack()

        tk.Label(master, text="Contraseña:").pack()
        self.password_entry = tk.Entry(master, show="*")
        self.password_entry.pack()

        # Registro / Login
        self.choice_var = tk.StringVar(value="2")
        tk.Radiobutton(master, text="Registro", variable=self.choice_var, value="1").pack()
        tk.Radiobutton(master, text="Login", variable=self.choice_var, value="2").pack()

        tk.Button(master, text="Enviar", command=self.authenticate).pack(pady=10)

        # Mensajes
        tk.Label(master, text="Mensaje (máx 144 chars):").pack()
        self.message_entry = tk.Entry(master, width=50)
        self.message_entry.pack()
        tk.Button(master, text="Enviar mensaje", command=self.send_message).pack(pady=10)

        # Log
        self.log_text = tk.Text(master, height=10)
        self.log_text.pack()

    def authenticate(self):
        choice = self.choice_var.get()
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        if not username or not password:
            messagebox.showwarning("Advertencia", "Usuario y contraseña obligatorios")
            return

        try:
            self.conn.recv(1024)  # bienvenida
            self.conn.sendall((choice + "\n").encode('utf-8'))
            self.conn.recv(1024)  # "Usuario: "
            self.conn.sendall((username + "\n").encode('utf-8'))
            self.conn.recv(1024)  # "Contraseña: "
            self.conn.sendall((password + "\n").encode('utf-8'))
            response = self.conn.recv(1024).decode('utf-8')
            self.log(response)
            if "fallido" in response.lower() or "ya existe" in response.lower():
                messagebox.showerror("Error", response)
        except Exception as e:
            messagebox.showerror("Error", f"Error en autenticación:\n{e}")

    def send_message(self):
        text = self.message_entry.get().strip()[:144]
        if not text:
            messagebox.showwarning("Advertencia", "Mensaje vacío")
            return
        try:
            self.conn.recv(1024)  # prompt de enviar mensaje
            self.conn.sendall((text + "\n").encode('utf-8'))
            response = self.conn.recv(1024).decode('utf-8')
            self.log(response)
            self.message_entry.delete(0, tk.END)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo enviar mensaje:\n{e}")

    def log(self, text):
        self.log_text.insert(tk.END, f"{text}\n")
        self.log_text.see(tk.END)

if __name__ == "__main__":
    root = tk.Tk()
    app = SSLClientGUI(root)
    root.mainloop()
