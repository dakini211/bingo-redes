"""Widget de carton de Bingo 5x5."""

from typing import Callable, List, Optional, Set

import customtkinter as ctk

from comun_py.modelo import Carton, TipoJuego
from comun_py.validador import ValidadorCarton
from cliente_py.ui import tema


class CartonView(ctk.CTkFrame):
    LETRAS = ("B", "I", "N", "G", "O")

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        carton: Carton,
        on_marcar: Callable[[str, int, int, int], None],
    ) -> None:
        super().__init__(
            master,
            fg_color=tema.BG_CARD,
            border_color=tema.BORDER_CARD,
            border_width=1,
            corner_radius=8,
        )
        self.carton = carton
        self._on_marcar = on_marcar
        self._botones: List[List[ctk.CTkButton]] = []
        self._construir()

    def _construir(self) -> None:
        # Cabecera del carton
        cab = ctk.CTkFrame(self, fg_color="transparent")
        cab.pack(fill="x", padx=10, pady=(8, 6))

        ctk.CTkLabel(
            cab,
            text=f"SERIAL #{self.carton.serial}",
            font=tema.fuente(11, negrita=True, mono=True),
            text_color=tema.TEXT_SECONDARY,
        ).pack(side="left")

        self._lbl_estado = ctk.CTkLabel(
            cab,
            text="EN ESPERA",
            font=tema.fuente(9, negrita=True),
            text_color=tema.TEXT_MUTED,
            fg_color=tema.BG_INPUT,
            corner_radius=4,
            padx=8,
            pady=2,
        )
        self._lbl_estado.pack(side="right")

        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        for col in range(5):
            grid.grid_columnconfigure(col, weight=1, uniform="celda_carton")
            letra = self.LETRAS[col]
            hdr = ctk.CTkLabel(
                grid,
                text=letra,
                font=tema.fuente(12, negrita=True),
                text_color=tema.TEXT_PRIMARY,
                fg_color=tema.COLORES_BINGO[letra],
                corner_radius=4,
                height=24,
            )
            hdr.grid(row=0, column=col, padx=2, pady=(0, 4), sticky="ew")

        self._botones = []
        for f in range(5):
            grid.grid_rowconfigure(f + 1, weight=1, uniform="fila_carton")
            fila_btns: List[ctk.CTkButton] = []
            for c in range(5):
                numero = self.carton.numeros[f][c]
                es_centro = f == 2 and c == 2
                texto = "★" if es_centro else str(numero)

                btn = ctk.CTkButton(
                    grid,
                    text=texto,
                    command=lambda r=f, col=c, n=numero: self._click_celda(r, col, n),
                    fg_color=tema.ACCENT_EMERALD if es_centro else tema.BG_INPUT,
                    hover_color=tema.ACCENT_EMERALD if es_centro else tema.BG_HOVER,
                    border_color=tema.ACCENT_GOLD if es_centro else tema.BORDER_SUBTLE,
                    border_width=1,
                    text_color=tema.BG_ROOT if es_centro else tema.TEXT_SECONDARY,
                    font=tema.fuente(14 if es_centro else 13, negrita=True, mono=not es_centro),
                    corner_radius=5,
                    width=42,
                    height=38,
                )
                btn.grid(row=f + 1, column=c, padx=2, pady=2, sticky="nsew")
                fila_btns.append(btn)
            self._botones.append(fila_btns)

    def _click_celda(self, fila: int, col: int, numero: int) -> None:
        if fila == 2 and col == 2:
            return
        self._on_marcar(self.carton.serial, fila, col, numero)

    def refrescar(
        self,
        bolitas_cantadas: Set[int],
        pendientes_automarcado: Set[int],
        modalidad: Optional[TipoJuego],
        partida_en_curso: bool,
    ) -> bool:
        es_ganador = False
        if modalidad is not None and partida_en_curso:
            faltantes = ValidadorCarton.faltantes_para_ganar(
                self.carton, bolitas_cantadas, modalidad
            )
            es_ganador = faltantes == 0
            if es_ganador:
                self._lbl_estado.configure(
                    text="BINGO LISTO",
                    fg_color=tema.ACCENT_GOLD,
                    text_color=tema.BG_ROOT,
                )
                self.configure(border_color=tema.ACCENT_GOLD, border_width=2)
            elif faltantes == 1:
                self._lbl_estado.configure(
                    text="A 1 DE BINGO",
                    fg_color=tema.ACCENT_AMBER,
                    text_color=tema.BG_ROOT,
                )
                self.configure(border_color=tema.ACCENT_AMBER, border_width=1)
            else:
                self._lbl_estado.configure(
                    text=f"FALTAN {faltantes}",
                    fg_color=tema.BG_INPUT,
                    text_color=tema.TEXT_MUTED,
                )
                self.configure(border_color=tema.BORDER_CARD, border_width=1)
        else:
            self._lbl_estado.configure(
                text="LISTO" if not partida_en_curso else "EN JUEGO",
                fg_color=tema.BG_INPUT,
                text_color=tema.TEXT_MUTED,
            )
            self.configure(border_color=tema.BORDER_CARD, border_width=1)

        for f in range(5):
            for c in range(5):
                btn = self._botones[f][c]
                if f == 2 and c == 2:
                    btn.configure(
                        fg_color=tema.ACCENT_EMERALD,
                        hover_color=tema.ACCENT_EMERALD,
                        border_color=tema.ACCENT_GOLD if es_ganador else tema.ACCENT_EMERALD,
                        border_width=2 if es_ganador else 1,
                        text_color=tema.BG_ROOT,
                    )
                    continue

                numero = self.carton.numeros[f][c]
                marcado = self.carton.marcados[f][c]
                pendiente = (not marcado) and (numero in pendientes_automarcado)
                cantada = numero in bolitas_cantadas

                if marcado:
                    btn.configure(
                        fg_color=tema.ACCENT_EMERALD,
                        hover_color="#059669",
                        border_color=tema.ACCENT_GOLD if es_ganador else tema.ACCENT_EMERALD,
                        border_width=1,
                        text_color=tema.BG_ROOT,
                    )
                elif pendiente:
                    btn.configure(
                        fg_color=tema.BG_CYAN_TINT,
                        hover_color="#164E63",
                        border_color=tema.ACCENT_CYAN,
                        border_width=2,
                        text_color=tema.ACCENT_CYAN,
                    )
                elif cantada:
                    btn.configure(
                        fg_color=tema.BG_HOVER,
                        hover_color="#2D3B55",
                        border_color=tema.ACCENT_BLUE,
                        border_width=1,
                        text_color=tema.TEXT_PRIMARY,
                    )
                else:
                    btn.configure(
                        fg_color=tema.BG_INPUT,
                        hover_color=tema.BG_INPUT,
                        border_color=tema.BORDER_SUBTLE,
                        border_width=1,
                        text_color=tema.TEXT_SECONDARY,
                    )

        return es_ganador
