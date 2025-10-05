#!/usr/bin/env python3
# cliente_gui_hmac.py


import socket
import threading
import tkinter as tk
from tkinter import ttk, messagebox
import time
import secrets
import hmac
import hashlib

HOST = "127.0.0.1"
PORT = 3030

class BancoClienteApp(tk.Tk):
    def __init__(self):
        super().__init__()

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass

        self.title("Banco Seguro · Cliente")
        self.geometry("800x500")
        self.resizable(False, False)

        self.client = None
        self.current_user = None
        self.session_id = None
        self.session_key = None  # bytes

        self._connect_server()

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self._build_login_tab()
        self._build_register_tab()
        self.notebook.select(self.login_tab)

    # ------------------- Pestañas -------------------
    def _build_login_tab(self):
        self.login_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.login_tab, text="Iniciar sesión")
        frame = ttk.Frame(self.login_tab, padding=20)
        frame.pack(expand=True)

        ttk.Label(frame, text="Usuario:").grid(row=0, column=0, sticky="w", pady=5)
        self.username_entry = ttk.Entry(frame, width=30)
        self.username_entry.grid(row=0, column=1, pady=5)

        ttk.Label(frame, text="Contraseña:").grid(row=1, column=0, sticky="w", pady=5)
        self.password_entry = ttk.Entry(frame, show="*", width=30)
        self.password_entry.grid(row=1, column=1, pady=5)

        btn_login = ttk.Button(frame, text="Entrar",
                               command=lambda: threading.Thread(target=self.login, daemon=True).start())
        btn_login.grid(row=2, column=0, columnspan=2, pady=15)

    def _build_register_tab(self):
        self.register_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.register_tab, text="Registro")
        frame = ttk.Frame(self.register_tab, padding=20)
        frame.pack(expand=True)

        ttk.Label(frame, text="Nuevo usuario:").grid(row=0, column=0, sticky="w", pady=5)
        self.reg_user_entry = ttk.Entry(frame, width=30)
        self.reg_user_entry.grid(row=0, column=1, pady=5)

        ttk.Label(frame, text="Contraseña:").grid(row=1, column=0, sticky="w", pady=5)
        self.reg_pwd_entry = ttk.Entry(frame, show="*", width=30)
        self.reg_pwd_entry.grid(row=1, column=1, pady=5)

        btn_reg = ttk.Button(frame, text="Crear cuenta",
                             command=lambda: threading.Thread(target=self.registro, daemon=True).start())
        btn_reg.grid(row=2, column=0, columnspan=2, pady=15)

    def _build_transactions_tab(self):
        self.trans_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.trans_tab, text="Transacciones")
        frame = ttk.Frame(self.trans_tab, padding=15)
        frame.pack(fill="both", expand=True)

        form_frame = ttk.Frame(frame)
        form_frame.pack(pady=5)

        ttk.Label(form_frame, text="Origen:").grid(row=0, column=0, padx=5, pady=5)
        self.origen_entry = ttk.Entry(form_frame, width=20)
        self.origen_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(form_frame, text="Destino:").grid(row=0, column=2, padx=5, pady=5)
        self.destino_entry = ttk.Entry(form_frame, width=20)
        self.destino_entry.grid(row=0, column=3, padx=5, pady=5)

        ttk.Label(form_frame, text="Cantidad:").grid(row=0, column=4, padx=5, pady=5)
        self.cantidad_entry = ttk.Entry(form_frame, width=10)
        self.cantidad_entry.grid(row=0, column=5, padx=5, pady=5)

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(pady=10)

        btn_send = ttk.Button(btn_frame, text="Enviar",
                              command=lambda: threading.Thread(target=self.enviar_transaccion, daemon=True).start())
        btn_send.grid(row=0, column=0, padx=10)

        btn_refresh = ttk.Button(btn_frame, text="Actualizar",
                                 command=lambda: threading.Thread(target=self.ver_transacciones, daemon=True).start())
        btn_refresh.grid(row=0, column=1, padx=10)

        btn_logout = ttk.Button(btn_frame, text="Cerrar sesión", command=self.logout)
        btn_logout.grid(row=0, column=2, padx=10)

        table_frame = ttk.Frame(frame)
        table_frame.pack(fill="both", expand=True, pady=10)

        cols = ("Origen", "Destino", "Cantidad", "Fecha")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=15)
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, anchor="center", width=150)
        self.tree.pack(fill="both", expand=True)

    # ------------------- Conexión y utilidades -------------------
    def _connect_server(self):
        try:
            self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.client.connect((HOST, PORT))
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo conectar con el servidor: {e}")

    def _recv_response(self, timeout=0.5):
        try:
            self.client.settimeout(timeout)
            data = self.client.recv(8192)
            return data.decode("utf-8", errors="ignore")
        except Exception:
            return ""

    def _parse_login_response(self, resp: str):
        if not resp or not resp.startswith("OK"):
            return None, None
        parts = resp.strip().split()
        try:
            if "SESSION_ID" in parts and "SESSION_KEY" in parts:
                sid = parts[parts.index("SESSION_ID") + 1]
                sk_hex = parts[parts.index("SESSION_KEY") + 1]
                return sid, bytes.fromhex(sk_hex)
        except Exception:
            return None, None
        return None, None

    # ------------------- Acciones -------------------
    def login(self):
        try:
            user = self.username_entry.get().strip()
            pwd = self.password_entry.get().strip()
            if not user or not pwd:
                messagebox.showerror("Error", "Usuario y contraseña requeridos")
                return

            self.client.sendall(f"LOGIN {user} {pwd}\n".encode("utf-8"))
            response = self._recv_response()
            if not response:
                messagebox.showerror("Error", "Sin respuesta del servidor")
                return

            if response.startswith("OK"):
                sid, sk_bytes = self._parse_login_response(response)
                self.session_id = sid
                self.session_key = sk_bytes
                self.current_user = user

                if not hasattr(self, "trans_tab"):
                    self._build_transactions_tab()

                self.notebook.tab(self.login_tab, state="disabled")
                self.notebook.tab(self.register_tab, state="disabled")
                self.notebook.select(self.trans_tab)
                self.ver_transacciones()
            else:
                messagebox.showerror("Error", response)
        except Exception as e:
            messagebox.showerror("Error", f"Fallo de conexión: {e}")

    def registro(self):
        try:
            user = self.reg_user_entry.get().strip()
            pwd = self.reg_pwd_entry.get().strip()
            if not user or not pwd:
                messagebox.showerror("Error", "Usuario y contraseña requeridos")
                return

            self.client.sendall(f"REGISTRO {user} {pwd}\n".encode("utf-8"))
            response = self._recv_response()
            if response.startswith("OK"):
                self.username_entry.delete(0, tk.END); self.username_entry.insert(0, user)
                self.password_entry.delete(0, tk.END); self.password_entry.insert(0, pwd)
                self.login()
            else:
                messagebox.showerror("Error", response)
        except Exception as e:
            messagebox.showerror("Error", f"Fallo de conexión: {e}")

    def logout(self):
        try:
            try:
                self.client.sendall("LOGOUT\n".encode("utf-8"))
                _ = self._recv_response()
            except Exception:
                pass
        finally:
            self.current_user = None
            self.session_id = None
            self.session_key = None

            self.username_entry.delete(0, tk.END)
            self.password_entry.delete(0, tk.END)
            self.reg_user_entry.delete(0, tk.END)
            self.reg_pwd_entry.delete(0, tk.END)

            if hasattr(self, "trans_tab"):
                self.notebook.forget(self.trans_tab)
                del self.trans_tab

            self.notebook.tab(self.login_tab, state="normal")
            self.notebook.tab(self.register_tab, state="normal")
            self.notebook.select(self.login_tab)

    def ver_transacciones(self):
        try:
            self.client.sendall("VER_TRANSACCIONES\n".encode("utf-8"))
            data = self._recv_response(timeout=1.0)
            for row in getattr(self, "tree", []).get_children():
                try:
                    self.tree.delete(row)
                except Exception:
                    pass
            if data and data.strip() and not data.strip().startswith("NO_DATA"):
                for linea in data.strip().split("\n"):
                    partes = linea.split("|")
                    if len(partes) == 4:
                        self.tree.insert("", "end", values=[str(p) for p in partes])
        except Exception as e:
            messagebox.showerror("Error", f"No se pudieron cargar transacciones: {e}")

    def enviar_transaccion(self):
        try:
            if not self.current_user or not self.session_key:
                messagebox.showerror("Error", "Debes iniciar sesión primero")
                return

            origen = self.origen_entry.get().strip()
            destino = self.destino_entry.get().strip()
            cantidad = self.cantidad_entry.get().strip()
            if not origen or not destino or not cantidad:
                messagebox.showerror("Error", "Todos los campos son obligatorios")
                return

            try:
                cantidad_val = float(cantidad)
            except ValueError:
                messagebox.showerror("Error", "Cantidad inválida")
                return

            nonce = secrets.token_hex(16)
            timestamp_str = str(time.time())
            message = f"{self.current_user}|{origen}|{destino}|{cantidad_val}|{nonce}|{timestamp_str}".encode("utf-8")
            mac_hex = hmac.new(self.session_key, message, hashlib.sha256).hexdigest()

            comando = f"TRANSACCION {origen} {destino} {cantidad_val} {nonce} {timestamp_str} {mac_hex}\n"
            self.client.sendall(comando.encode("utf-8"))

            response = self._recv_response(timeout=1.0)
            if not response:
                messagebox.showerror("Error", "Sin respuesta del servidor")
                return

            if response.startswith("OK"):
                messagebox.showinfo("Éxito", "Transacción realizada")
                self.ver_transacciones()
                self.destino_entry.delete(0, tk.END)
                self.cantidad_entry.delete(0, tk.END)
            else:
                messagebox.showerror("Error", response.strip())
        except Exception as e:
            messagebox.showerror("Error", f"Fallo de envío: {e}")

if __name__ == "__main__":
    app = BancoClienteApp()
    app.mainloop()
