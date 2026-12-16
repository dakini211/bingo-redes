"""Vista principal del jugador."""

import time
from typing import Callable, Dict, List, Optional, Set

import customtkinter as ctk

from comun_py.modelo import Carton, TipoJuego, Usuario
from comun_py.validador import ValidadorCarton
from cliente_py.red.cliente_tcp import ClienteTCP
from cliente_py.ui import tema
from cliente_py.ui.carton_view import CartonView
from cliente_py.ui.tablero_jugador import TableroJugador


class ArenaJugador(ctk.CTkFrame):
    SEGUNDOS_AUTOMARCADO = 10.0
    SEGUNDOS_AUTOBINGO = 10.0

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        cliente: ClienteTCP,
        usuario: Usuario,
        on_desconectar: Callable[[], None],
    ) -> None:
        super().__init__(master, fg_color=tema.BG_ROOT)
        self._cliente = cliente
        self._usuario = usuario
        self._on_desconectar = on_desconectar

        self._cartones: List[Carton] = []
        self._vistas_carton: Dict[str, CartonView] = {}
        self._historial: List[int] = []
        self._bolitas_cantadas: Set[int] = set()
        self._modalidad: Optional[TipoJuego] = None
        self._partida_en_curso: bool = False
        self._bingo_cantado: bool = False
        self._tiene_carton_ganador: bool = False
        self._precio_carton: float = 10.0
        self._premio_partida: float = 100.0

        # Temporizadores de 10 segundos
        self._pendientes_automarcado: Dict[int, float] = {}
        self._serial_autobingo: Optional[str] = None
        self._deadline_autobingo: Optional[float] = None
        self._after_tick_id: Optional[str] = None
        self._modal_ganador: Optional[ctk.CTkToplevel] = None

        self._ultimas_bolitas: List[tema.BolitaCanvas] = []
        self._construir()
        self._actualizar_controles_compra()
        self._iniciar_tick_temporizadores()

    def _construir(self) -> None:
        # Barra superior
        navbar = ctk.CTkFrame(
            self,
            fg_color=tema.BG_PANEL,
            corner_radius=0,
            height=62,
        )
        navbar.pack(fill="x")
        navbar.pack_propagate(False)

        ctk.CTkFrame(self, fg_color=tema.BORDER_SUBTLE, height=1).pack(fill="x")

        marca = ctk.CTkFrame(navbar, fg_color="transparent")
        marca.pack(side="left", padx=(20, 16), pady=10)
        ctk.CTkLabel(
            marca,
            text="BINGO LAN",
            font=tema.fuente(15, negrita=True),
            text_color=tema.TEXT_PRIMARY,
        ).pack(anchor="w")
        ctk.CTkLabel(
            marca,
            text="SALA DE JUEGO",
            font=tema.fuente(9, negrita=True),
            text_color=tema.ACCENT_CYAN,
        ).pack(anchor="w")

        self._lbl_kpi_jugador = self._bloque_kpi(
            navbar, "JUGADOR", f"{self._usuario.nombre} ({self._usuario.id})", tema.TEXT_PRIMARY
        )
        self._lbl_kpi_saldo = self._bloque_kpi(
            navbar, "SALDO", f"${self._usuario.saldo:.2f}", tema.ACCENT_GOLD
        )

        # Modalidad activa
        ctk.CTkFrame(navbar, fg_color=tema.BORDER_SUBTLE, width=1, height=32).pack(
            side="left", padx=(6, 14), pady=15
        )
        bloque_mod = ctk.CTkFrame(navbar, fg_color="transparent")
        bloque_mod.pack(side="left", padx=(0, 8), pady=10)

        self._icono_modalidad = tema.VistaPatronModalidad(
            bloque_mod, tamano=36, bg=tema.BG_PANEL, modalidad=None
        )
        self._icono_modalidad.pack(side="left", padx=(0, 10))

        txt_mod = ctk.CTkFrame(bloque_mod, fg_color="transparent")
        txt_mod.pack(side="left")
        ctk.CTkLabel(
            txt_mod,
            text="MODALIDAD ACTIVA",
            font=tema.fuente(9, negrita=True),
            text_color=tema.TEXT_DIM,
        ).pack(anchor="w")
        self._lbl_kpi_modalidad = ctk.CTkLabel(
            txt_mod,
            text="EN ESPERA",
            font=tema.fuente(13, negrita=True),
            text_color=tema.TEXT_SECONDARY,
        )
        self._lbl_kpi_modalidad.pack(anchor="w")

        ctk.CTkButton(
            navbar,
            text="Desconectar",
            command=self._desconectar,
            fg_color=tema.BG_GHOST,
            hover_color=tema.ACCENT_RED,
            border_color=tema.BORDER_STRONG,
            border_width=1,
            text_color=tema.TEXT_SECONDARY,
            font=tema.fuente(12, negrita=True),
            corner_radius=6,
            width=116,
            height=34,
        ).pack(side="right", padx=20)

        # Cuerpo principal: cartones a la izquierda, biombo y tablero a la derecha
        cuerpo = ctk.CTkFrame(self, fg_color=tema.BG_ROOT)
        cuerpo.pack(fill="both", expand=True, padx=14, pady=8)
        cuerpo.grid_columnconfigure(0, weight=7)
        cuerpo.grid_columnconfigure(1, weight=3)
        cuerpo.grid_rowconfigure(0, weight=1)

        self._construir_area_cartones(cuerpo)
        self._construir_riel_derecho(cuerpo)

    def _bloque_kpi(
        self,
        parent: ctk.CTkFrame,
        etiqueta: str,
        valor: str,
        color_valor: str,
    ) -> ctk.CTkLabel:
        ctk.CTkFrame(parent, fg_color=tema.BORDER_SUBTLE, width=1, height=32).pack(
            side="left", padx=(6, 14), pady=15
        )
        bloque = ctk.CTkFrame(parent, fg_color="transparent")
        bloque.pack(side="left", padx=(0, 8), pady=10)

        ctk.CTkLabel(
            bloque,
            text=etiqueta,
            font=tema.fuente(9, negrita=True),
            text_color=tema.TEXT_DIM,
        ).pack(anchor="w")

        lbl_val = ctk.CTkLabel(
            bloque,
            text=valor,
            font=tema.fuente(13, negrita=True, mono=True),
            text_color=color_valor,
        )
        lbl_val.pack(anchor="w")
        return lbl_val

    def _construir_area_cartones(self, parent: ctk.CTkFrame) -> None:
        col_izq = ctk.CTkFrame(parent, fg_color="transparent")
        col_izq.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        col_izq.grid_columnconfigure(0, weight=1)
        col_izq.grid_rowconfigure(2, weight=1)

        # Barra de compra de cartones
        barra_compra = ctk.CTkFrame(
            col_izq,
            fg_color=tema.BG_CARD,
            border_color=tema.BORDER_CARD,
            border_width=1,
            corner_radius=8,
        )
        barra_compra.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        izq_compra = ctk.CTkFrame(barra_compra, fg_color="transparent")
        izq_compra.pack(side="left", padx=14, pady=6)

        self._lbl_conteo_cartones = ctk.CTkLabel(
            izq_compra,
            text="CARTONES ACTIVOS: 0 / 4",
            font=tema.fuente(11, negrita=True, mono=True),
            text_color=tema.TEXT_SECONDARY,
        )
        self._lbl_conteo_cartones.pack(anchor="w")

        self._lbl_info_economica = ctk.CTkLabel(
            izq_compra,
            text=f"Precio cartón: ${self._precio_carton:.2f}  |  Premio: ${self._premio_partida:.2f}",
            font=tema.fuente(10, mono=True),
            text_color=tema.ACCENT_GOLD,
        )
        self._lbl_info_economica.pack(anchor="w")

        cont_der = ctk.CTkFrame(barra_compra, fg_color="transparent")
        cont_der.pack(side="right", padx=12, pady=8)

        ctk.CTkLabel(
            cont_der,
            text="Cantidad:",
            font=tema.fuente(11),
            text_color=tema.TEXT_MUTED,
        ).pack(side="left", padx=(0, 6))

        self._combo_cantidad = ctk.CTkComboBox(
            cont_der,
            values=["1", "2", "3", "4"],
            fg_color=tema.BG_INPUT,
            border_color=tema.BORDER_STRONG,
            button_color=tema.BORDER_STRONG,
            dropdown_fg_color=tema.BG_PANEL,
            text_color=tema.TEXT_PRIMARY,
            font=tema.fuente(12, mono=True),
            state="readonly",
            width=70,
            height=32,
        )
        self._combo_cantidad.set("1")
        self._combo_cantidad.pack(side="left", padx=(0, 8))

        self._btn_comprar = ctk.CTkButton(
            cont_der,
            text="Comprar Cartones",
            command=self._comprar_cartones,
            fg_color=tema.ACCENT_BLUE,
            hover_color="#2563EB",
            text_color="#FFFFFF",
            text_color_disabled="#94A3B8",
            font=tema.fuente(12, negrita=True),
            corner_radius=6,
            width=148,
            height=32,
        )
        self._btn_comprar.pack(side="left")

        # Avisos de temporizadores de 10 segundos (altura fija para evitar saltos en los cartones)
        self._zona_timers = ctk.CTkFrame(col_izq, fg_color="transparent", height=58)
        self._zona_timers.grid(row=1, column=0, sticky="ew")
        self._zona_timers.pack_propagate(False)

        # Aviso de auto-marcado
        self._frame_automark = ctk.CTkFrame(
            self._zona_timers,
            fg_color=tema.BG_CYAN_TINT,
            border_color=tema.ACCENT_CYAN,
            border_width=1,
            corner_radius=6,
        )
        self._lbl_automark = ctk.CTkLabel(
            self._frame_automark,
            text="",
            font=tema.fuente(11, negrita=True),
            text_color=tema.ACCENT_CYAN,
        )
        self._lbl_automark.pack(anchor="w", padx=12, pady=(6, 3))
        self._bar_automark = ctk.CTkProgressBar(
            self._frame_automark,
            fg_color=tema.BG_INPUT,
            progress_color=tema.ACCENT_CYAN,
            height=6,
        )
        self._bar_automark.set(1.0)
        self._bar_automark.pack(fill="x", padx=12, pady=(0, 8))

        # Aviso de auto-bingo
        self._frame_autobingo = ctk.CTkFrame(
            self._zona_timers,
            fg_color="#2A1219",
            border_color=tema.ACCENT_ROSE,
            border_width=1,
            corner_radius=6,
        )
        self._lbl_autobingo = ctk.CTkLabel(
            self._frame_autobingo,
            text="",
            font=tema.fuente(12, negrita=True),
            text_color=tema.ACCENT_GOLD,
        )
        self._lbl_autobingo.pack(anchor="w", padx=12, pady=(6, 3))
        self._bar_autobingo = ctk.CTkProgressBar(
            self._frame_autobingo,
            fg_color=tema.BG_INPUT,
            progress_color=tema.ACCENT_ROSE,
            height=7,
        )
        self._bar_autobingo.set(1.0)
        self._bar_autobingo.pack(fill="x", padx=12, pady=(0, 8))

        # Cuadricula de cartones
        self._grid_cartones = ctk.CTkFrame(col_izq, fg_color="transparent")
        self._grid_cartones.grid(row=2, column=0, sticky="nsew", pady=(6, 8))
        self._renderizar_cartones()

        # Barra inferior y boton de cantar bingo
        pie = ctk.CTkFrame(
            col_izq,
            fg_color=tema.BG_CARD,
            border_color=tema.BORDER_CARD,
            border_width=1,
            corner_radius=8,
        )
        pie.grid(row=3, column=0, sticky="ew")

        self._lbl_mensaje = ctk.CTkLabel(
            pie,
            text="Compra entre 1 y 4 cartones antes de que el administrador inicie la partida.",
            font=tema.fuente(11),
            text_color=tema.TEXT_MUTED,
        )
        self._lbl_mensaje.pack(side="left", padx=14, pady=12)

        self._btn_cantar_bingo = ctk.CTkButton(
            pie,
            text="¡CANTAR BINGO!",
            command=self._cantar_bingo_manual,
            fg_color="#1E293B",
            hover_color="#1E293B",
            border_color="#334155",
            border_width=1,
            text_color="#FFFFFF",
            text_color_disabled="#94A3B8",
            font=tema.fuente(14, negrita=True),
            corner_radius=6,
            width=190,
            height=42,
            state="disabled",
        )
        self._btn_cantar_bingo.pack(side="right", padx=12, pady=8)

    def _construir_riel_derecho(self, parent: ctk.CTkFrame) -> None:
        col_der = ctk.CTkFrame(parent, fg_color="transparent")
        col_der.grid(row=0, column=1, sticky="nsew")
        col_der.grid_columnconfigure(0, weight=1)
        col_der.grid_rowconfigure(1, weight=1)

        # Bolita actual y ultimas 6
        card_biombo = ctk.CTkFrame(
            col_der,
            fg_color=tema.BG_CARD,
            border_color=tema.BORDER_CARD,
            border_width=1,
            corner_radius=8,
        )
        card_biombo.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        top_biombo = ctk.CTkFrame(card_biombo, fg_color="transparent")
        top_biombo.pack(fill="x", padx=14, pady=(12, 8))

        self._bolita_hero = tema.BolitaCanvas(
            top_biombo, tamano=94, bg=tema.BG_CARD, resaltado=False
        )
        self._bolita_hero.pack(side="left", padx=(0, 14))

        info_b = ctk.CTkFrame(top_biombo, fg_color="transparent")
        info_b.pack(side="left", fill="both", expand=True)

        ctk.CTkLabel(
            info_b,
            text="BOLITA ACTUAL",
            font=tema.fuente(10, negrita=True),
            text_color=tema.TEXT_DIM,
        ).pack(anchor="w")

        self._lbl_bolita_actual = ctk.CTkLabel(
            info_b,
            text="--",
            font=tema.fuente(24, negrita=True, mono=True),
            text_color=tema.TEXT_PRIMARY,
        )
        self._lbl_bolita_actual.pack(anchor="w", pady=(2, 2))

        self._lbl_turno = ctk.CTkLabel(
            info_b,
            text="Turno 0 / 75",
            font=tema.fuente(11, mono=True),
            text_color=tema.TEXT_MUTED,
        )
        self._lbl_turno.pack(anchor="w")

        ctk.CTkLabel(
            card_biombo,
            text="ÚLTIMAS 6 BOLITAS",
            font=tema.fuente(9, negrita=True),
            text_color=tema.TEXT_DIM,
        ).pack(anchor="w", padx=14, pady=(2, 4))

        tira = ctk.CTkFrame(card_biombo, fg_color="transparent")
        tira.pack(anchor="w", padx=14, pady=(0, 12))

        self._ultimas_bolitas.clear()
        for idx in range(6):
            c = tema.BolitaCanvas(tira, tamano=40, bg=tema.BG_CARD, resaltado=False)
            c.pack(side="left", padx=(0 if idx == 0 else 5, 0))
            self._ultimas_bolitas.append(c)

        # Tablero 1-75
        self._tablero = TableroJugador(col_der)
        self._tablero.grid(row=1, column=0, sticky="nsew")

    def _renderizar_cartones(self) -> None:
        for widget in self._grid_cartones.winfo_children():
            widget.destroy()
        self._vistas_carton.clear()

        for i in range(2):
            self._grid_cartones.grid_columnconfigure(i, weight=0, uniform="")
            self._grid_cartones.grid_rowconfigure(i, weight=0, uniform="")

        if not self._cartones:
            vacio = ctk.CTkFrame(
                self._grid_cartones,
                fg_color=tema.BG_PANEL,
                border_color=tema.BORDER_SUBTLE,
                border_width=1,
                corner_radius=8,
            )
            vacio.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.72, relheight=0.55)
            ctk.CTkLabel(
                vacio,
                text="Aún no tienes cartones para esta ronda",
                font=tema.fuente(15, negrita=True),
                text_color=tema.TEXT_SECONDARY,
            ).pack(expand=True, pady=(28, 4))
            ctk.CTkLabel(
                vacio,
                text="Usa el selector superior para comprar de 1 a 4 cartones.",
                font=tema.fuente(12),
                text_color=tema.TEXT_MUTED,
            ).pack(expand=True, pady=(0, 28))
            return

        total = len(self._cartones)
        columnas = 1 if total == 1 else 2
        filas = 1 if total <= 2 else 2

        for c in range(columnas):
            self._grid_cartones.grid_columnconfigure(c, weight=1, uniform="c_grid")
        for f in range(filas):
            self._grid_cartones.grid_rowconfigure(f, weight=1, uniform="f_grid")

        for idx, carton in enumerate(self._cartones):
            fila = idx // columnas
            col = idx % columnas
            vista = CartonView(self._grid_cartones, carton, on_marcar=self._al_marcar_celda)
            vista.grid(row=fila, column=col, sticky="nsew", padx=5, pady=5)
            self._vistas_carton[carton.serial] = vista

        self._refrescar_todos_cartones()

    def _comprar_cartones(self) -> None:
        if self._partida_en_curso:
            return
        try:
            cantidad = int(self._combo_cantidad.get())
        except ValueError:
            return
        if len(self._cartones) + cantidad > 4:
            self.mostrar_estado("Solo puedes tener un máximo de 4 cartones por ronda.", es_error=True)
            return
        self._cliente.comprar_cartones(cantidad)
        self.mostrar_estado(f"Solicitando {cantidad} cartón(es) al servidor...")

    def _al_marcar_celda(self, serial: str, fila: int, col: int, numero: int) -> None:
        if numero not in self._bolitas_cantadas:
            self.mostrar_estado(
                f"La bolita {ValidadorCarton.formatear_bolita(numero)} aún no ha sido cantada.",
                es_error=True,
            )
            return

        vista = self._vistas_carton.get(serial)
        if not vista or vista.carton.marcados[fila][col]:
            return

        vista.carton.marcados[fila][col] = True

        # Cancelar temporizador si ya no quedan casillas pendientes con este numero
        if not self._hay_celda_sin_marcar(numero):
            self._pendientes_automarcado.pop(numero, None)

        self._refrescar_todos_cartones()
        self._verificar_victoria_y_autobingo()

    def _hay_celda_sin_marcar(self, numero: int) -> bool:
        for carton in self._cartones:
            for f in range(5):
                for c in range(5):
                    if carton.numeros[f][c] == numero and not carton.marcados[f][c]:
                        return True
        return False

    def _marcar_numero_en_todos(self, numero: int) -> None:
        for carton in self._cartones:
            for f in range(5):
                for c in range(5):
                    if carton.numeros[f][c] == numero:
                        carton.marcados[f][c] = True

    def _refrescar_todos_cartones(self) -> List[str]:
        pendientes = set(self._pendientes_automarcado.keys())
        ganadores: List[str] = []
        for serial, vista in self._vistas_carton.items():
            if vista.refrescar(
                self._bolitas_cantadas,
                pendientes,
                self._modalidad,
                self._partida_en_curso,
            ):
                ganadores.append(serial)
        self._tiene_carton_ganador = bool(ganadores)
        self._actualizar_estilo_boton_bingo()
        return ganadores

    def _verificar_victoria_y_autobingo(self) -> None:
        if not self._partida_en_curso or self._bingo_cantado or self._modalidad is None:
            return
        ganadores = self._refrescar_todos_cartones()
        if ganadores and self._serial_autobingo is None:
            self._serial_autobingo = ganadores[0]
            self._deadline_autobingo = time.monotonic() + self.SEGUNDOS_AUTOBINGO
            self.mostrar_estado(
                f"¡BINGO detectado en el cartón #{self._serial_autobingo}! Puedes cantarlo ahora."
            )

    def _cantar_bingo_manual(self) -> None:
        if not self._partida_en_curso or not self._cartones:
            return
        ganadores = self._refrescar_todos_cartones()
        if ganadores:
            serial = ganadores[0]
        elif self._serial_autobingo:
            serial = self._serial_autobingo
        elif self._modalidad is not None:
            mejor = min(
                self._cartones,
                key=lambda c: ValidadorCarton.faltantes_para_ganar(
                    c, self._bolitas_cantadas, self._modalidad, solo_marcados=True
                ),
            )
            serial = mejor.serial
        else:
            serial = self._cartones[0].serial
        self._enviar_canto_bingo(serial)

    def _enviar_canto_bingo(self, serial: str) -> None:
        self._serial_autobingo = None
        self._deadline_autobingo = None
        self._ocultar_banner_autobingo()
        self._bingo_cantado = True
        self._cliente.cantar_bingo(serial)
        self.mostrar_estado(f"Cantando BINGO para el cartón #{serial}...")

    def _actualizar_estilo_boton_bingo(self) -> None:
        puede_cantar = self._partida_en_curso and len(self._cartones) > 0
        if not puede_cantar:
            self._btn_cantar_bingo.configure(
                state="disabled",
                fg_color="#1E293B",
                hover_color="#1E293B",
                border_color="#334155",
                border_width=1,
                text_color="#FFFFFF",
                text_color_disabled="#94A3B8",
            )
        elif self._tiene_carton_ganador:
            self._btn_cantar_bingo.configure(
                state="normal",
                fg_color="#E11D48",
                hover_color="#BE123C",
                border_color="#FB7185",
                border_width=1,
                text_color="#FFFFFF",
            )
        else:
            self._btn_cantar_bingo.configure(
                state="normal",
                fg_color="#2563EB",
                hover_color="#1D4ED8",
                border_color="#3B82F6",
                border_width=1,
                text_color="#FFFFFF",
            )

    def _actualizar_controles_compra(self) -> None:
        total = len(self._cartones)
        restantes = max(0, 4 - total)
        self._lbl_conteo_cartones.configure(text=f"CARTONES ACTIVOS: {total} / 4")

        if self._partida_en_curso or restantes == 0:
            self._btn_comprar.configure(
                state="disabled",
                fg_color="#1E293B",
                border_color="#334155",
                border_width=1,
                text_color_disabled="#94A3B8",
            )
            self._combo_cantidad.configure(state="disabled")
        else:
            opciones = [str(i) for i in range(1, restantes + 1)]
            self._combo_cantidad.configure(values=opciones, state="readonly")
            if self._combo_cantidad.get() not in opciones:
                self._combo_cantidad.set("1")
            self._btn_comprar.configure(
                state="normal",
                fg_color=tema.ACCENT_BLUE,
                hover_color="#2563EB",
                border_width=0,
                text_color="#FFFFFF",
            )

        self._actualizar_estilo_boton_bingo()

    # Ciclo de temporizadores cada 100 ms
    def _iniciar_tick_temporizadores(self) -> None:
        self._procesar_temporizadores()

    def _procesar_temporizadores(self) -> None:
        ahora = time.monotonic()

        # Auto-marcado tras 10 segundos
        expirados = [n for n, dl in self._pendientes_automarcado.items() if ahora >= dl]
        if expirados:
            for num in expirados:
                self._pendientes_automarcado.pop(num, None)
                self._marcar_numero_en_todos(num)
                self.mostrar_estado(
                    f"Auto-marcado aplicado para {ValidadorCarton.formatear_bolita(num)}."
                )
            self._refrescar_todos_cartones()
            self._verificar_victoria_y_autobingo()

        if self._pendientes_automarcado:
            num_prox, dl_prox = min(self._pendientes_automarcado.items(), key=lambda x: x[1])
            rest = max(0.0, dl_prox - ahora)
            self._lbl_automark.configure(
                text=f"Auto-marcado de {ValidadorCarton.formatear_bolita(num_prox)} en {rest:.1f}s (haz clic en la casilla para marcar ahora)"
            )
            self._bar_automark.set(min(1.0, max(0.0, rest / self.SEGUNDOS_AUTOMARCADO)))
            if not self._frame_automark.winfo_ismapped():
                self._frame_automark.pack(fill="x", pady=(0, 6))
        else:
            self._ocultar_banner_automark()

        # Auto-canto de bingo tras 10 segundos
        if self._serial_autobingo and self._deadline_autobingo is not None:
            rest_b = max(0.0, self._deadline_autobingo - ahora)
            if rest_b <= 0.0:
                self._enviar_canto_bingo(self._serial_autobingo)
            else:
                self._lbl_autobingo.configure(
                    text=f"¡BINGO detectado en cartón #{self._serial_autobingo}! Auto-canto en {rest_b:.1f}s..."
                )
                self._bar_autobingo.set(min(1.0, max(0.0, rest_b / self.SEGUNDOS_AUTOBINGO)))
                if not self._frame_autobingo.winfo_ismapped():
                    self._frame_autobingo.pack(fill="x", pady=(0, 6))
        else:
            self._ocultar_banner_autobingo()

        self._after_tick_id = self.after(250, self._procesar_temporizadores)

    def _ocultar_banner_automark(self) -> None:
        if self._frame_automark.winfo_ismapped():
            self._frame_automark.pack_forget()

    def _ocultar_banner_autobingo(self) -> None:
        if self._frame_autobingo.winfo_ismapped():
            self._frame_autobingo.pack_forget()

    def cancelar_temporizadores(self) -> None:
        self._pendientes_automarcado.clear()
        self._serial_autobingo = None
        self._deadline_autobingo = None
        self._ocultar_banner_automark()
        self._ocultar_banner_autobingo()
        if self._after_tick_id is not None:
            try:
                self.after_cancel(self._after_tick_id)
            except Exception:
                pass
            self._after_tick_id = None

    # Eventos del servidor
    def manejar_cartones_asignados(self, lista_datos: list) -> None:
        nuevos = [Carton.desde_dict(item) for item in lista_datos]
        self._cartones.extend(nuevos)
        self._renderizar_cartones()
        self._actualizar_controles_compra()
        self.mostrar_estado(f"Se asignaron {len(nuevos)} cartón(es). ¡Buena suerte!")

    def manejar_actualizar_saldo(self, nuevo_saldo: float) -> None:
        self._usuario.saldo = float(nuevo_saldo)
        self._lbl_kpi_saldo.configure(text=f"${self._usuario.saldo:.2f}")

    def manejar_inicio_juego(self, datos: dict) -> None:
        nombre_mod = datos.get("modalidad", "CARTON_LLENO")
        try:
            modalidad = TipoJuego[nombre_mod]
        except KeyError:
            modalidad = TipoJuego.CARTON_LLENO

        self._modalidad = modalidad
        self._partida_en_curso = True
        self._bingo_cantado = False
        self._tiene_carton_ganador = False
        self._historial.clear()
        self._bolitas_cantadas.clear()
        self._pendientes_automarcado.clear()
        self._serial_autobingo = None
        self._deadline_autobingo = None
        self._ocultar_banner_automark()
        self._ocultar_banner_autobingo()

        # Reiniciar marcas de los cartones
        for carton in self._cartones:
            carton.marcados = [[False for _ in range(5)] for _ in range(5)]
            carton.marcados[2][2] = True

        self._icono_modalidad.actualizar(modalidad)
        self._lbl_kpi_modalidad.configure(text=modalidad.value, text_color=tema.ACCENT_CYAN)
        self._bolita_hero.actualizar(None, resaltado=False)
        self._lbl_bolita_actual.configure(text="--")
        self._lbl_turno.configure(text="Turno 0 / 75")
        for c in self._ultimas_bolitas:
            c.actualizar(None, resaltado=False)
        self._tablero.reiniciar()

        self._actualizar_controles_compra()
        self._refrescar_todos_cartones()
        self.mostrar_estado(f"¡Partida iniciada! Modalidad: {modalidad.value}")

    def manejar_bolita(self, datos: dict) -> None:
        numero = int(datos.get("numero", -1))
        historial = [int(x) for x in datos.get("historial", [])]
        self._historial = historial
        self._bolitas_cantadas = set(historial)

        self._bolita_hero.actualizar(numero, resaltado=True)
        self._lbl_bolita_actual.configure(text=ValidadorCarton.formatear_bolita(numero))
        self._lbl_turno.configure(text=f"Turno {len(historial)} / 75")

        recientes = list(reversed(historial[-6:]))
        for idx, canvas in enumerate(self._ultimas_bolitas):
            num = recientes[idx] if idx < len(recientes) else None
            canvas.actualizar(num, resaltado=(idx == 0 and num is not None))

        self._tablero.actualizar(historial, numero)

        # Si el jugador se reconectó con historial previo, marcar automáticamente bolitas anteriores
        if len(historial) > 1:
            for bolita_previa in historial[:-1]:
                if bolita_previa not in self._pendientes_automarcado and self._hay_celda_sin_marcar(bolita_previa):
                    self._marcar_numero_en_todos(bolita_previa)

        # Iniciar temporizador de 10s si el numero esta sin marcar en algun carton
        if self._hay_celda_sin_marcar(numero):
            self._pendientes_automarcado[numero] = time.monotonic() + self.SEGUNDOS_AUTOMARCADO

        self._refrescar_todos_cartones()
        self._verificar_victoria_y_autobingo()

    def manejar_bingo_invalido(self, mensaje: str) -> None:
        self._bingo_cantado = False
        self.mostrar_estado(f"Bingo rechazado: {mensaje}", es_error=True)

    def manejar_config_partida(self, datos: dict) -> None:
        self._precio_carton = float(datos.get("precio_carton", self._precio_carton))
        self._premio_partida = float(datos.get("premio_partida", self._premio_partida))
        self._lbl_info_economica.configure(
            text=f"Precio cartón: ${self._precio_carton:.2f}  |  Premio: ${self._premio_partida:.2f}"
        )

        nombre_mod = datos.get("modalidad")
        if nombre_mod:
            try:
                nueva_mod = TipoJuego[nombre_mod]
            except KeyError:
                nueva_mod = None
            if nueva_mod is not None:
                cambio = self._modalidad != nueva_mod
                self._modalidad = nueva_mod
                self._icono_modalidad.actualizar(nueva_mod)
                if self._partida_en_curso:
                    self._lbl_kpi_modalidad.configure(
                        text=nueva_mod.value, text_color=tema.ACCENT_CYAN
                    )
                else:
                    self._lbl_kpi_modalidad.configure(
                        text=f"{nueva_mod.value} (en espera)", text_color=tema.TEXT_SECONDARY
                    )
                if cambio:
                    ganadores = self._refrescar_todos_cartones()
                    if self._serial_autobingo and self._serial_autobingo not in ganadores:
                        self._serial_autobingo = None
                        self._deadline_autobingo = None
                        self._ocultar_banner_autobingo()
                    self._verificar_victoria_y_autobingo()
                    if self._partida_en_curso:
                        self.mostrar_estado(
                            f"El administrador cambió la modalidad a: {nueva_mod.value} (tus cartones siguen activos)."
                        )

    def _reiniciar_estado_visual_ronda(self, limpiar_cartones: bool = True) -> None:
        self._partida_en_curso = False
        self._bingo_cantado = False
        self._tiene_carton_ganador = False
        self._modalidad = None
        self._historial.clear()
        self._bolitas_cantadas.clear()
        self._pendientes_automarcado.clear()
        self._serial_autobingo = None
        self._deadline_autobingo = None
        self._ocultar_banner_automark()
        self._ocultar_banner_autobingo()

        self._icono_modalidad.actualizar(None)
        self._lbl_kpi_modalidad.configure(text="EN ESPERA", text_color=tema.TEXT_SECONDARY)
        self._bolita_hero.actualizar(None, resaltado=False)
        self._lbl_bolita_actual.configure(text="--")
        self._lbl_turno.configure(text="Turno 0 / 75")
        for c in self._ultimas_bolitas:
            c.actualizar(None, resaltado=False)
        self._tablero.reiniciar()

        if limpiar_cartones:
            self._cartones.clear()
        else:
            for carton in self._cartones:
                carton.marcados = [[False for _ in range(5)] for _ in range(5)]
                carton.marcados[2][2] = True

        self._renderizar_cartones()
        self._actualizar_controles_compra()

    def manejar_nueva_ronda(self, datos: dict) -> None:
        limpiar = bool(datos.get("limpiar_cartones", True))
        self._reiniciar_estado_visual_ronda(limpiar_cartones=limpiar)
        self.manejar_config_partida(datos)
        if limpiar:
            self.mostrar_estado("Nueva ronda abierta. Ya puedes comprar cartones.")
        else:
            self.mostrar_estado("Tablero reiniciado. Tus cartones comprados siguen activos.")

    def manejar_error(self, mensaje: str) -> None:
        if "agotaron las 75 bolitas" in mensaje.lower():
            self._reiniciar_estado_visual_ronda()
        self.mostrar_estado(mensaje, es_error=True)

    def manejar_ganador(self, datos: dict) -> None:
        self._reiniciar_estado_visual_ronda()

        nombre = datos.get("nombre", "Jugador")
        serial = datos.get("serial", "")
        premio = float(datos.get("premio", 0.0))
        es_mio = datos.get("id") == self._usuario.id

        self.mostrar_estado(
            f"Partida finalizada. Ganador: {nombre} (Cartón #{serial}, Premio ${premio:.2f})"
        )
        self._mostrar_modal_ganador(nombre, serial, premio, es_mio)

    def _mostrar_modal_ganador(
        self, nombre: str, serial: str, premio: float, es_mio: bool
    ) -> None:
        if self._modal_ganador is not None and self._modal_ganador.winfo_exists():
            self._modal_ganador.destroy()

        modal = ctk.CTkToplevel(self)
        modal.title("Resultado de la Partida")
        modal.geometry("420x280")
        modal.resizable(False, False)
        modal.configure(fg_color=tema.BG_ROOT)
        modal.transient(self.winfo_toplevel())
        modal.grab_set()
        self._modal_ganador = modal

        card = ctk.CTkFrame(
            modal,
            fg_color=tema.BG_CARD,
            border_color=tema.ACCENT_GOLD,
            border_width=2,
            corner_radius=10,
        )
        card.pack(fill="both", expand=True, padx=18, pady=18)

        ctk.CTkLabel(
            card,
            text="¡FELICIDADES, GANASTE!" if es_mio else "¡TENEMOS GANADOR!",
            font=tema.fuente(12, negrita=True),
            text_color=tema.ACCENT_GOLD,
        ).pack(pady=(20, 4))

        ctk.CTkLabel(
            card,
            text=nombre,
            font=tema.fuente(22, negrita=True),
            text_color=tema.TEXT_PRIMARY,
        ).pack(pady=(0, 4))

        ctk.CTkLabel(
            card,
            text=f"Cartón ganador: #{serial}",
            font=tema.fuente(12, mono=True),
            text_color=tema.TEXT_MUTED,
        ).pack(pady=(0, 10))

        ctk.CTkLabel(
            card,
            text=f"+ ${premio:.2f}",
            font=tema.fuente(24, negrita=True, mono=True),
            text_color=tema.ACCENT_EMERALD if es_mio else tema.ACCENT_GOLD,
        ).pack(pady=(0, 18))

        ctk.CTkButton(
            card,
            text="Continuar",
            command=modal.destroy,
            fg_color=tema.ACCENT_BLUE,
            hover_color="#2563EB",
            text_color=tema.TEXT_PRIMARY,
            font=tema.fuente(13, negrita=True),
            corner_radius=6,
            width=140,
            height=36,
        ).pack(pady=(0, 16))

    def mostrar_estado(self, texto: str, es_error: bool = False) -> None:
        self._lbl_mensaje.configure(
            text=texto,
            text_color=tema.ACCENT_ROSE if es_error else tema.TEXT_MUTED,
        )

    def _desconectar(self) -> None:
        self.cancelar_temporizadores()
        self._on_desconectar()
