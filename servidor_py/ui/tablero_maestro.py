"""Tablero maestro 1-75 del servidor."""

from typing import Dict, List, Optional

import customtkinter as ctk

from servidor_py.ui import tema


class TableroMaestro(ctk.CTkFrame):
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
        encabezado = ctk.CTkFrame(self, fg_color="transparent")
        encabezado.pack(fill="x", padx=14, pady=(10, 6))

        ctk.CTkLabel(
            encabezado,
            text="TABLERO MAESTRO (1 - 75)",
            font=tema.fuente(11, negrita=True),
            text_color=tema.TEXT_MUTED,
        ).pack(side="left")

        self._lbl_conteo = ctk.CTkLabel(
            encabezado,
            text="0 / 75 CANTADAS",
            font=tema.fuente(11, negrita=True, mono=True),
            text_color=tema.ACCENT_CYAN,
        )
        self._lbl_conteo.pack(side="right")

        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        for col in range(16):
            grid.grid_columnconfigure(col, weight=1, uniform="tablero")

        for fila_idx, letra in enumerate(self.LETRAS):
            grid.grid_rowconfigure(fila_idx, weight=1)
            color_letra = tema.COLORES_BINGO[letra]

            hdr = ctk.CTkLabel(
                grid,
                text=letra,
                font=tema.fuente(13, negrita=True),
                text_color=tema.TEXT_PRIMARY,
                fg_color=color_letra,
                corner_radius=4,
                height=30,
            )
            hdr.grid(row=fila_idx, column=0, padx=(0, 6), pady=3, sticky="nsew")

            inicio = fila_idx * 15 + 1
            for offset in range(15):
                numero = inicio + offset
                lbl = ctk.CTkLabel(
                    grid,
                    text=f"{numero:02d}",
                    font=tema.fuente(11, negrita=True, mono=True),
                    text_color=tema.TEXT_DIM,
                    fg_color=tema.BG_INPUT,
                    corner_radius=4,
                    height=30,
                )
                lbl.grid(row=fila_idx, column=offset + 1, padx=2, pady=3, sticky="nsew")
                self._celdas[numero] = lbl

    def actualizar(self, historial: List[int], actual: Optional[int] = None) -> None:
        cantadas = set(historial)
        self._lbl_conteo.configure(text=f"{len(cantadas)} / 75 CANTADAS")

        for numero, lbl in self._celdas.items():
            if actual is not None and numero == actual:
                lbl.configure(
                    fg_color=tema.ACCENT_CYAN,
                    text_color=tema.BG_ROOT,
                )
            elif numero in cantadas:
                lbl.configure(
                    fg_color=tema.color_bolita(numero),
                    text_color=tema.TEXT_PRIMARY,
                )
            else:
                lbl.configure(
                    fg_color=tema.BG_INPUT,
                    text_color=tema.TEXT_DIM,
                )

    def reiniciar(self) -> None:
        self.actualizar([], None)
