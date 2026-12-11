"""Aplicación gráfica inicial del servidor (equivalente a ServidorApp.java)."""

import tkinter as tk

from servidor_py.bd.conexion_sqlite import ConexionSQLite


def main() -> None:
    ConexionSQLite.inicializar_bd()

    root = tk.Tk()
    root.title("Bingo LAN - Administrador")
    root.geometry("500x350")

    titulo = tk.Label(root, text="Servidor de Bingo - Listo", font=("Arial", 14))
    titulo.pack(expand=True)

    root.mainloop()


if __name__ == "__main__":
    main()
