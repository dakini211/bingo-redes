"""Tablero 1-75 del panel del jugador."""

from typing import Dict, List, Optional

import customtkinter as ctk

from cliente_py.ui import tema


class TableroJugador(ctk.CTkFrame):
    LETRAS = ("B", "I", "N", "G", "O")

    def __init__(self, master: ctk.CTkBaseClass) -> None:
        super().__init__(
            master,
            fg_color=tema.BG_CARD,
            border_color=tema.BORDER_CARD,
            border_width=1,
            corner_radius=8,
        )
        self._celdas: Dict[int, ctk.CTkLabel] = {}
        self._construir()

    def _construir(self) -> None:
        cab = ctk.CTkFrame(self, fg_color="transparent")
        cab.pack(fill="x", padx=12, pady=(10, 6))

        ctk.CTkLabel(
            cab,
            text="TABLERO 1 - 75",
            font=tema.fuente(10, negrita=True),
            text_color=tema.TEXT_MUTED,
        ).pack(side="left")

        self._lbl_conteo = ctk.CTkLabel(
            cab,
            text="0 / 75",
            font=tema.fuente(10, negrita=True, mono=True),
            text_color=tema.ACCENT_CYAN,
        )
        self._lbl_conteo.pack(side="right")

        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # 5 columnas B-I-N-G-O por 15 filas elásticas
        for fila in range(15):
            grid.grid_rowconfigure(fila + 1, weight=1)

        for col_idx, letra in enumerate(self.LETRAS):
            grid.grid_columnconfigure(col_idx, weight=1, uniform="tjug")
            hdr = ctk.CTkLabel(
                grid,
                text=letra,
                font=tema.fuente(10, negrita=True),
                text_color=tema.TEXT_PRIMARY,
                fg_color=tema.COLORES_BINGO[letra],
                corner_radius=4,
                height=20,
            )
            hdr.grid(row=0, column=col_idx, padx=2, pady=(0, 3), sticky="ew")

            inicio = col_idx * 15 + 1
            for fila in range(15):
                numero = inicio + fila
                lbl = ctk.CTkLabel(
                    grid,
                    text=f"{numero:02d}",
                    font=tema.fuente(9, negrita=True, mono=True),
                    text_color=tema.TEXT_DIM,
                    fg_color=tema.BG_INPUT,
                    corner_radius=3,
                    height=15,
                )
                lbl.grid(row=fila + 1, column=col_idx, padx=2, pady=1, sticky="nsew")
                self._celdas[numero] = lbl

    def actualizar(self, historial: List[int], actual: Optional[int] = None) -> None:
        cantadas = set(historial)
        self._lbl_conteo.configure(text=f"{len(cantadas)} / 75")

        for numero, lbl in self._celdas.items():
            if actual is not None and numero == actual:
                lbl.configure(fg_color=tema.ACCENT_CYAN, text_color=tema.BG_ROOT)
            elif numero in cantadas:
                lbl.configure(
                    fg_color=tema.color_bolita(numero),
                    text_color=tema.TEXT_PRIMARY,
                )
            else:
                lbl.configure(fg_color=tema.BG_INPUT, text_color=tema.TEXT_DIM)

    def reiniciar(self) -> None:
        self.actualizar([], None)
