"""Aplicación gráfica inicial del cliente (equivalente a ClienteApp.java)."""

import tkinter as tk


def main() -> None:
    root = tk.Tk()
    root.title("Bingo LAN - Jugador")
    root.geometry("500x350")

    titulo = tk.Label(root, text="Cliente de Bingo - Listo", font=("Arial", 14))
    titulo.pack(expand=True)

    root.mainloop()


if __name__ == "__main__":
    main()
