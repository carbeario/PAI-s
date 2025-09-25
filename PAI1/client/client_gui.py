import tkinter as tk
from tkinter import messagebox, ttk
import socket
import threading

HOST = "127.0.0.1"
PORT = 3030

class BancoClienteApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Banco Seguro")
        self.geometry("750x550")
        self.configure(bg="#f4f6f9")

        # Conexión al servidor
        self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.client.connect((HOST, PORT))

        self.current_user = None

        # Frames
        self.login_frame = self.crear_login_frame()
        self.transacciones_frame = self.crear_transacciones_frame()
        self.login_frame.pack(fill="both", expand=True)

    # --------------------------- LOGIN ---------------------------
    def crear_login_frame(self):
        frame = tk.Frame(self, bg="#f4f6f9")
        tk.Label(frame, text="💳 Bienvenido a Banco Seguro",
                 font=("Helvetica", 20, "bold"), bg="#f4f6f9", fg="#2c3e50").pack(pady=40)
        tk.Label(frame, text="Usuario", font=("Helvetica", 12), bg="#f4f6f9").pack(pady=5)
        self.username_entry = tk.Entry(frame, font=("Helvetica", 12))
        self.username_entry.pack(pady=5)
        tk.Label(frame, text="Contraseña", font=("Helvetica", 12), bg="#f4f6f9").pack(pady=5)
        self.password_entry = tk.Entry(frame, show="*", font=("Helvetica", 12))
        self.password_entry.pack(pady=5)

        # Botones con threading para no bloquear GUI
        tk.Button(frame, text="Iniciar Sesión", font=("Helvetica", 12, "bold"),
                  bg="#3498db", fg="white", relief="flat", padx=10, pady=5,
                  command=lambda: threading.Thread(target=self.login, daemon=True).start()).pack(pady=20)
        tk.Button(frame, text="Registrarse", font=("Helvetica", 12, "bold"),
                  bg="#2ecc71", fg="white", relief="flat", padx=10, pady=5,
                  command=lambda: threading.Thread(target=self.registro, daemon=True).start()).pack()
        return frame

    # --------------------------- TRANSACCIONES ---------------------------
    def crear_transacciones_frame(self):
        frame = tk.Frame(self, bg="#f4f6f9")
        tk.Label(frame, text="📑 Tus Transacciones",
                 font=("Helvetica", 18, "bold"), bg="#f4f6f9", fg="#2c3e50").pack(pady=20)

        # Tabla
        cols = ("Origen", "Destino", "Cantidad", "Fecha")
        self.tree = ttk.Treeview(frame, columns=cols, show="headings", height=10)
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=150, anchor="center")
        self.tree.pack(pady=10, fill="both", expand=True, side="left")

        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side="right", fill="y")

        # Formulario de transacción
        form_frame = tk.Frame(frame, bg="#f4f6f9")
        form_frame.pack(pady=20)
        tk.Label(form_frame, text="Origen:", font=("Helvetica", 12), bg="#f4f6f9").grid(row=0, column=0, padx=5, pady=5)
        self.origen_entry = tk.Entry(form_frame, font=("Helvetica", 12))
        self.origen_entry.grid(row=0, column=1, padx=5, pady=5)
        tk.Label(form_frame, text="Destino:", font=("Helvetica", 12), bg="#f4f6f9").grid(row=0, column=2, padx=5, pady=5)
        self.destino_entry = tk.Entry(form_frame, font=("Helvetica", 12))
        self.destino_entry.grid(row=0, column=3, padx=5, pady=5)
        tk.Label(form_frame, text="Cantidad:", font=("Helvetica", 12), bg="#f4f6f9").grid(row=0, column=4, padx=5, pady=5)
        self.cantidad_entry = tk.Entry(form_frame, font=("Helvetica", 12))
        self.cantidad_entry.grid(row=0, column=5, padx=5, pady=5)

        # Botones de transacción con threading
        tk.Button(frame, text="➕ Nueva Transacción", font=("Helvetica", 12, "bold"),
                  bg="#e67e22", fg="white", relief="flat", padx=10, pady=5,
                  command=lambda: threading.Thread(target=self.enviar_transaccion, daemon=True).start()).pack(pady=10)
        tk.Button(frame, text="Cerrar Sesión", font=("Helvetica", 12, "bold"),
                  bg="#c0392b", fg="white", relief="flat", padx=10, pady=5,
                  command=self.logout).pack(pady=5)
        return frame

    # --------------------------- FUNCIONES ---------------------------
    def show_frame(self, frame):
        for f in (self.login_frame, self.transacciones_frame):
            f.pack_forget()  # Oculta todos los frames
        frame.pack(fill="both", expand=True)

    def login(self):
        try:
            user, pwd = self.username_entry.get().strip(), self.password_entry.get().strip()
            if not user or not pwd:
                messagebox.showerror("Error", "Usuario y contraseña requeridos")
                return
            self.client.sendall(f"LOGIN {user} {pwd}".encode("utf-8"))
            response = self.client.recv(1024).decode("utf-8")
            if response.startswith("OK"):
                self.current_user = user
                self.show_frame(self.transacciones_frame)
                self.ver_transacciones()
            else:
                messagebox.showerror("Error", response)
        except Exception as e:
            messagebox.showerror("Error", f"Fallo de conexión: {e}")

    def registro(self):
        try:
            user, pwd = self.username_entry.get().strip(), self.password_entry.get().strip()
            if not user or not pwd:
                messagebox.showerror("Error", "Usuario y contraseña requeridos")
                return
            self.client.sendall(f"REGISTRO {user} {pwd}".encode("utf-8"))
            response = self.client.recv(1024).decode("utf-8")
            if response.startswith("OK"):
                self.current_user = user
                self.show_frame(self.transacciones_frame)
                self.ver_transacciones()
            else:
                messagebox.showerror("Error", response)
        except Exception as e:
            messagebox.showerror("Error", f"Fallo de conexión: {e}")

    def ver_transacciones(self):
        """Carga las transacciones del usuario actual de forma segura."""
        if not self.current_user:
            return
        try:
            self.client.sendall("VER_TRANSACCIONES".encode("utf-8"))
            data = self.client.recv(8192).decode("utf-8")
            for row in self.tree.get_children():
                self.tree.delete(row)
            if data.strip():
                for linea in data.strip().split("\n"):
                    partes = linea.split("|")
                    if len(partes) != 4:
                        continue  # evita crashes si hay datos mal formateados
                    origen, destino, cantidad, fecha = partes
                    self.tree.insert("", "end", values=(origen, destino, cantidad, fecha))
        except Exception as e:
            messagebox.showerror("Error", f"No se pudieron cargar transacciones: {e}")

    def enviar_transaccion(self):
        try:
            origen = self.origen_entry.get().strip()
            destino = self.destino_entry.get().strip()
            cantidad = self.cantidad_entry.get().strip()
            if not origen or not destino or not cantidad:
                messagebox.showerror("Error", "Todos los campos son obligatorios")
                return
            try:
                float(cantidad)
            except ValueError:
                messagebox.showerror("Error", "Cantidad inválida")
                return
            self.client.sendall(f"TRANSACCION {origen} {destino} {cantidad}".encode("utf-8"))
            response = self.client.recv(1024).decode("utf-8")
            if response.startswith("OK"):
                messagebox.showinfo("Éxito", "Transacción registrada")
                self.ver_transacciones()  # refresco inmediato
                self.origen_entry.delete(0, tk.END)
                self.destino_entry.delete(0, tk.END)
                self.cantidad_entry.delete(0, tk.END)
            else:
                messagebox.showerror("Error", response)
        except Exception as e:
            messagebox.showerror("Error", f"Fallo de conexión: {e}")

    def logout(self):
        self.current_user = None
        self.show_frame(self.login_frame)

if __name__ == "__main__":
    app = BancoClienteApp()
    app.mainloop()
