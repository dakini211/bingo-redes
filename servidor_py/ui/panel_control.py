"""Panel de control de partida del servidor."""

import sqlite3
from datetime import datetime
from tkinter import messagebox
from typing import Callable, List, Optional

import customtkinter as ctk

from comun_py.modelo import TipoJuego
from comun_py.validador import ValidadorCarton
from servidor_py.money import cents
from servidor_py.red.servidor_tcp import ServidorTCP
from servidor_py.ui import tema
from servidor_py.ui.tablero_maestro import TableroMaestro


class PanelControl(ctk.CTkFrame):
    def __init__(
        self,
        master: ctk.CTkBaseClass,
        servidor: ServidorTCP,
        on_estado_cambio: Callable[[], None],
    ) -> None:
        super().__init__(master, fg_color=tema.BG_ROOT)
        self._servidor = servidor
        self._on_estado_cambio = on_estado_cambio

        self._mapa_modalidades = {m.value: m for m in TipoJuego}
        self._ultimas_bolitas: List[tema.BolitaCanvas] = []
        self._construir()
        if self._servidor.gestor.is_partida_en_curso():
            historial = self._servidor.gestor.get_historial_ordenado()
            self._actualizar_visual_biombo(historial, historial[-1] if historial else None)
        self.actualizar_controles()
        self.actualizar_jugadores()

    def _construir(self) -> None:
        self.grid_columnconfigure(0, weight=7)
        self.grid_columnconfigure(1, weight=3)
        self.grid_rowconfigure(0, weight=1)

        # Columna izquierda: biombo, tablero maestro y bitacora
        col_izq = ctk.CTkFrame(self, fg_color="transparent")
        col_izq.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        col_izq.grid_rowconfigure(0, weight=0)
        col_izq.grid_rowconfigure(1, weight=0)
        col_izq.grid_rowconfigure(2, weight=1)
        col_izq.grid_columnconfigure(0, weight=1)

        self._construir_biombo(col_izq)

        self._tablero = TableroMaestro(col_izq)
        self._tablero.grid(row=1, column=0, sticky="ew", pady=(0, 12))

        self._construir_bitacora(col_izq)

        # Columna derecha: configuracion y lista de jugadores
        col_der = ctk.CTkFrame(self, fg_color="transparent")
        col_der.grid(row=0, column=1, sticky="nsew")
        col_der.grid_rowconfigure(0, weight=0)
        col_der.grid_rowconfigure(1, weight=1)
        col_der.grid_columnconfigure(0, weight=1)

        self._construir_configuracion(col_der)
        self._construir_lista_jugadores(col_der)

    def _construir_biombo(self, parent: ctk.CTkFrame) -> None:
        card = ctk.CTkFrame(
            parent,
            fg_color=tema.BG_CARD,
            border_color=tema.BORDER_CARD,
            border_width=1,
            corner_radius=8,
        )
        card.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        card.grid_columnconfigure(1, weight=1)

        # Bolita actual
        izq = ctk.CTkFrame(card, fg_color="transparent")
        izq.grid(row=0, column=0, padx=18, pady=14)

        self._bolita_hero = tema.BolitaCanvas(izq, tamano=112, bg=tema.BG_CARD, resaltado=False)
        self._bolita_hero.pack()

        # Turno y ultimas 6 bolitas
        der = ctk.CTkFrame(card, fg_color="transparent")
        der.grid(row=0, column=1, sticky="nsew", padx=(4, 18), pady=14)

        fila_top = ctk.CTkFrame(der, fg_color="transparent")
        fila_top.pack(fill="x")

        self._lbl_bolita_texto = ctk.CTkLabel(
            fila_top,
            text="BIOMBO EN ESPERA",
            font=tema.fuente(18, negrita=True),
            text_color=tema.TEXT_PRIMARY,
        )
        self._lbl_bolita_texto.pack(side="left")

        self._lbl_turno = ctk.CTkLabel(
            fila_top,
            text="TURNO 0  |  RESTANTES 75",
            font=tema.fuente(11, negrita=True, mono=True),
            text_color=tema.TEXT_MUTED,
        )
        self._lbl_turno.pack(side="right")

        ctk.CTkLabel(
            der,
            text="ÚLTIMAS BOLITAS CANTADAS",
            font=tema.fuente(10, negrita=True),
            text_color=tema.TEXT_DIM,
        ).pack(anchor="w", pady=(10, 4))

        tira = ctk.CTkFrame(der, fg_color="transparent")
        tira.pack(anchor="w")

        self._ultimas_bolitas.clear()
        for idx in range(6):
            canvas = tema.BolitaCanvas(tira, tamano=46, bg=tema.BG_CARD, resaltado=False)
            canvas.pack(side="left", padx=(0 if idx == 0 else 6, 0))
            self._ultimas_bolitas.append(canvas)

    def _construir_bitacora(self, parent: ctk.CTkFrame) -> None:
        card = ctk.CTkFrame(
            parent,
            fg_color=tema.BG_CARD,
            border_color=tema.BORDER_CARD,
            border_width=1,
            corner_radius=8,
        )
        card.grid(row=2, column=0, sticky="nsew")
        card.grid_rowconfigure(1, weight=1)
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card,
            text="BITÁCORA DE EVENTOS EN VIVO",
            font=tema.fuente(11, negrita=True),
            text_color=tema.TEXT_MUTED,
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(10, 4))

        self._txt_log = ctk.CTkTextbox(
            card,
            fg_color=tema.BG_INPUT,
            text_color=tema.TEXT_SECONDARY,
            border_color=tema.BORDER_SUBTLE,
            border_width=1,
            corner_radius=6,
            font=tema.fuente(11, mono=True),
            state="disabled",
        )
        self._txt_log.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

    def _construir_configuracion(self, parent: ctk.CTkFrame) -> None:
        card = ctk.CTkFrame(
            parent,
            fg_color=tema.BG_CARD,
            border_color=tema.BORDER_CARD,
            border_width=1,
            corner_radius=8,
        )
        card.grid(row=0, column=0, sticky="ew", pady=(0, 12))

        ctk.CTkLabel(
            card,
            text="CONTROL DE PARTIDA",
            font=tema.fuente(11, negrita=True),
            text_color=tema.TEXT_MUTED,
        ).pack(anchor="w", padx=14, pady=(12, 8))

        # Selector de modalidad
        fila_mod = ctk.CTkFrame(
            card,
            fg_color=tema.BG_INPUT,
            border_color=tema.BORDER_SUBTLE,
            border_width=1,
            corner_radius=6,
        )
        fila_mod.pack(fill="x", padx=14, pady=(0, 12))
        fila_mod.grid_columnconfigure(0, weight=1)

        col_mod = ctk.CTkFrame(fila_mod, fg_color="transparent")
        col_mod.grid(row=0, column=0, sticky="ew", padx=(10, 10), pady=8)

        ctk.CTkLabel(
            col_mod,
            text="MODALIDAD DE VICTORIA",
            font=tema.fuente(9, negrita=True),
            text_color=tema.TEXT_DIM,
        ).pack(anchor="w", pady=(0, 4))

        valores_mod = list(self._mapa_modalidades.keys())
        self._combo_modalidad = ctk.CTkOptionMenu(
            col_mod,
            values=valores_mod,
            command=self._al_cambiar_modalidad,
            fg_color=tema.BG_PANEL,
            button_color=tema.BG_CARD,
            button_hover_color=tema.BG_HOVER,
            dropdown_fg_color=tema.BG_PANEL,
            dropdown_hover_color=tema.BG_HOVER,
            dropdown_text_color=tema.TEXT_PRIMARY,
            text_color=tema.TEXT_PRIMARY,
            font=tema.fuente(12),
            dropdown_font=tema.fuente(11),
            corner_radius=5,
            height=34,
        )
        modalidad = self._servidor.gestor.get_modalidad_activa()
        self._combo_modalidad.set(modalidad.value)
        self._combo_modalidad.pack(fill="x")

        self._vista_patron = tema.VistaPatronModalidad(
            fila_mod,
            tamano=58,
            bg=tema.BG_INPUT,
            modalidad=modalidad,
        )
        self._vista_patron.grid(row=0, column=1, sticky="e", padx=(0, 10), pady=8)

        # Precio del carton y premio
        fila_montos = ctk.CTkFrame(card, fg_color="transparent")
        fila_montos.pack(fill="x", padx=14, pady=(0, 12))
        fila_montos.grid_columnconfigure(0, weight=1)
        fila_montos.grid_columnconfigure(1, weight=1)

        c1 = ctk.CTkFrame(fila_montos, fg_color="transparent")
        c1.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkLabel(
            c1,
            text="Precio cartón ($)",
            font=tema.fuente(11),
            text_color=tema.TEXT_MUTED,
        ).pack(anchor="w", pady=(0, 3))
        self._entry_precio = ctk.CTkEntry(
            c1,
            fg_color=tema.BG_INPUT,
            border_color=tema.BORDER_STRONG,
            text_color=tema.TEXT_PRIMARY,
            font=tema.fuente(12, mono=True),
            height=34,
        )
        self._entry_precio.insert(0, f"{self._servidor.precio_carton:.2f}")
        self._entry_precio.pack(fill="x")

        c2 = ctk.CTkFrame(fila_montos, fg_color="transparent")
        c2.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        ctk.CTkLabel(
            c2,
            text="Premio partida ($)",
            font=tema.fuente(11),
            text_color=tema.TEXT_MUTED,
        ).pack(anchor="w", pady=(0, 3))
        self._entry_premio = ctk.CTkEntry(
            c2,
            fg_color=tema.BG_INPUT,
            border_color=tema.BORDER_STRONG,
            text_color=tema.ACCENT_GOLD,
            font=tema.fuente(12, negrita=True, mono=True),
            height=34,
        )
        self._entry_premio.insert(0, f"{self._servidor.premio_partida:.2f}")
        self._entry_premio.pack(fill="x")

        self._entry_precio.bind("<FocusOut>", lambda _e: self._aplicar_y_notificar_montos())
        self._entry_premio.bind("<FocusOut>", lambda _e: self._aplicar_y_notificar_montos())
        self._entry_precio.bind("<Return>", lambda _e: self._aplicar_y_notificar_montos())
        self._entry_premio.bind("<Return>", lambda _e: self._aplicar_y_notificar_montos())

        self._btn_aplicar_montos = ctk.CTkButton(
            card,
            text="Aplicar Precio / Premio",
            command=self._aplicar_y_notificar_montos,
            fg_color=tema.BG_GHOST,
            hover_color=tema.BG_HOVER,
            border_color=tema.BORDER_STRONG,
            border_width=1,
            text_color=tema.ACCENT_CYAN,
            font=tema.fuente(11, negrita=True),
            corner_radius=6,
            height=28,
        )
        self._btn_aplicar_montos.pack(fill="x", padx=14, pady=(0, 10))

        # Botones de control
        self._btn_iniciar = ctk.CTkButton(
            card,
            text="Iniciar Partida",
            command=self._iniciar_partida,
            fg_color=tema.ACCENT_EMERALD,
            hover_color="#059669",
            text_color=tema.BG_ROOT,
            text_color_disabled=tema.TEXT_MUTED,
            font=tema.fuente(13, negrita=True),
            corner_radius=6,
            height=38,
        )
        self._btn_iniciar.pack(fill="x", padx=14, pady=(0, 8))

        self._btn_sacar = ctk.CTkButton(
            card,
            text="Sacar Bolita del Biombo",
            command=self._sacar_bolita,
            fg_color=tema.ACCENT_GOLD,
            hover_color="#D97706",
            border_color="#FBBF24",
            border_width=1,
            text_color=tema.BG_ROOT,
            text_color_disabled=tema.TEXT_MUTED,
            font=tema.fuente(13, negrita=True),
            corner_radius=6,
            height=42,
        )
        self._btn_sacar.pack(fill="x", padx=14, pady=(0, 8))

        self._btn_nueva_ronda = ctk.CTkButton(
            card,
            text="Nueva Ronda",
            command=self._nueva_ronda,
            fg_color=tema.BG_GHOST,
            hover_color=tema.BG_HOVER,
            border_color=tema.BORDER_STRONG,
            border_width=1,
            text_color=tema.TEXT_SECONDARY,
            font=tema.fuente(12, negrita=True),
            corner_radius=6,
            height=34,
        )
        self._btn_nueva_ronda.pack(fill="x", padx=14, pady=(0, 14))

    def _construir_lista_jugadores(self, parent: ctk.CTkFrame) -> None:
        card = ctk.CTkFrame(
            parent,
            fg_color=tema.BG_CARD,
            border_color=tema.BORDER_CARD,
            border_width=1,
            corner_radius=8,
        )
        card.grid(row=1, column=0, sticky="nsew")
        card.grid_rowconfigure(1, weight=1)
        card.grid_columnconfigure(0, weight=1)

        encabezado = ctk.CTkFrame(card, fg_color="transparent")
        encabezado.grid(row=0, column=0, sticky="ew", padx=14, pady=(10, 6))

        ctk.CTkLabel(
            encabezado,
            text="JUGADORES CONECTADOS",
            font=tema.fuente(11, negrita=True),
            text_color=tema.TEXT_MUTED,
        ).pack(side="left")

        self._lbl_total_jugadores = ctk.CTkLabel(
            encabezado,
            text="0",
            font=tema.fuente(11, negrita=True, mono=True),
            text_color=tema.ACCENT_CYAN,
        )
        self._lbl_total_jugadores.pack(side="right")

        self._lista_jugadores = ctk.CTkScrollableFrame(
            card,
            fg_color=tema.BG_INPUT,
            border_color=tema.BORDER_SUBTLE,
            border_width=1,
            corner_radius=6,
        )
        self._lista_jugadores.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

    def _al_cambiar_modalidad(self, valor: str) -> None:
        modalidad = self._mapa_modalidades.get(valor, TipoJuego.CARTON_LLENO)
        try:
            self._servidor.cambiar_modalidad(modalidad)
        except sqlite3.Error:
            self.agregar_log("No se pudo guardar la modalidad. Se conserva la anterior.")
        actual = self._servidor.gestor.get_modalidad_activa()
        self._combo_modalidad.set(actual.value)
        self._vista_patron.actualizar(actual)

    def _aplicar_montos(self) -> bool:
        try:
            precio = cents(self._entry_precio.get().strip()) / 100
            premio = cents(self._entry_premio.get().strip()) / 100
            self._servidor.configurar_montos(precio, premio)
        except ValueError:
            self.agregar_log("Usa montos positivos con un máximo de dos decimales.")
            return False
        except sqlite3.Error:
            self.agregar_log("No se pudieron guardar los montos. Se conservan los anteriores.")
            return False
        return True

    def _aplicar_y_notificar_montos(self) -> None:
        if self._servidor.gestor.is_partida_en_curso():
            return
        if self._aplicar_montos():
            self._servidor.notificar_config_partida()
            self._on_estado_cambio()
            self.agregar_log(
                f"Montos actualizados: Cartón ${self._servidor.precio_carton:.2f} | Premio ${self._servidor.premio_partida:.2f}"
            )

    def _iniciar_partida(self) -> None:
        if not self._aplicar_montos():
            return
        total_cartones = self._servidor.total_cartones_vendidos()
        if total_cartones == 0:
            if not messagebox.askyesno(
                "Sin cartones vendidos",
                "Actualmente hay 0 cartones vendidos en la ronda.\n¿Deseas iniciar la partida de todas formas?",
            ):
                return
        self._servidor.notificar_config_partida()
        modalidad = self._mapa_modalidades.get(
            self._combo_modalidad.get(), TipoJuego.CARTON_LLENO
        )
        try:
            self._servidor.iniciar_partida(modalidad)
        except sqlite3.Error:
            self.agregar_log("No se pudo guardar el inicio de la partida.")
            return
        self._actualizar_visual_biombo([], None)
        self.actualizar_controles()
        self._on_estado_cambio()

    def _sacar_bolita(self) -> None:
        try:
            bolita = self._servidor.sacar_y_enviar_bolita()
        except sqlite3.Error:
            self.agregar_log("No se pudo guardar la bolita. Intenta de nuevo.")
            return
        historial = self._servidor.gestor.get_historial_ordenado()
        actual = bolita if bolita != -1 else (historial[-1] if historial else None)
        self._actualizar_visual_biombo(historial, actual)
        self.actualizar_controles()
        self._on_estado_cambio()

    def _nueva_ronda(self) -> None:
        conservar_cartones = False
        total_cartones = self._servidor.total_cartones_vendidos()
        if total_cartones > 0:
            respuesta = messagebox.askyesnocancel(
                "Cartones activos en sala",
                f"Hay {total_cartones} cartón(es) comprado(s) en esta ronda.\n"
                "¿Deseas CONSERVAR los cartones de los jugadores?\n\n"
                "• Sí: Reinicia el tablero pero conserva los cartones comprados.\n"
                "• No: Borra todos los cartones y abre compras desde cero.\n"
                "• Cancelar: No hacer cambios.",
            )
            if respuesta is None:
                return
            conservar_cartones = bool(respuesta)

        if not self._aplicar_montos():
            return
        try:
            self._servidor.reiniciar_ronda(conservar_cartones=conservar_cartones)
        except sqlite3.Error:
            self.agregar_log("No se pudo reiniciar la partida. Intenta de nuevo.")
            return
        self._tablero.reiniciar()
        self._bolita_hero.actualizar(None, resaltado=False)
        for canvas in self._ultimas_bolitas:
            canvas.actualizar(None, resaltado=False)
        self._lbl_bolita_texto.configure(text="BIOMBO EN ESPERA")
        self._lbl_turno.configure(text="TURNO 0  |  RESTANTES 75")
        self.actualizar_controles()
        self.actualizar_jugadores()
        self._on_estado_cambio()

    def _actualizar_visual_biombo(
        self, historial: List[int], actual: Optional[int]
    ) -> None:
        self._tablero.actualizar(historial, actual)
        self._bolita_hero.actualizar(actual, resaltado=actual is not None)

        if actual is not None:
            self._lbl_bolita_texto.configure(
                text=f"BOLITA ACTUAL: {ValidadorCarton.formatear_bolita(actual)}"
            )
        else:
            self._lbl_bolita_texto.configure(text="PARTIDA LISTA PARA CANTAR")

        cantadas = len(historial)
        restantes = self._servidor.gestor.get_bolitas_restantes()
        self._lbl_turno.configure(text=f"TURNO {cantadas}  |  RESTANTES {restantes}")

        recientes = list(reversed(historial[-6:]))
        for idx, canvas in enumerate(self._ultimas_bolitas):
            num = recientes[idx] if idx < len(recientes) else None
            canvas.actualizar(num, resaltado=(idx == 0 and num is not None))

    def actualizar_controles(self) -> None:
        en_curso = self._servidor.gestor.is_partida_en_curso()
        if en_curso:
            self._btn_iniciar.configure(
                state="disabled",
                fg_color="#1E293B",
                border_color="#334155",
                border_width=1,
                text_color_disabled=tema.TEXT_MUTED,
            )
            self._btn_sacar.configure(
                state="normal",
                fg_color=tema.ACCENT_GOLD,
                hover_color="#D97706",
                border_color="#FBBF24",
                border_width=1,
                text_color=tema.BG_ROOT,
            )
        else:
            self._btn_iniciar.configure(
                state="normal",
                fg_color=tema.ACCENT_EMERALD,
                hover_color="#059669",
                border_width=0,
                text_color=tema.BG_ROOT,
            )
            self._btn_sacar.configure(
                state="disabled",
                fg_color="#1E293B",
                border_color=tema.BORDER_STRONG,
                border_width=1,
                text_color_disabled=tema.TEXT_MUTED,
            )
        if en_curso and self._servidor.gestor.get_bolitas_restantes() == 0:
            self._btn_sacar.configure(state="disabled")
            self._lbl_turno.configure(text="75 / 75  |  Esperando bingo")
        elif not en_curso and self._servidor.gestor.get_historial_ordenado():
            self._lbl_turno.configure(text="Ronda finalizada")
        self._combo_modalidad.configure(state="disabled" if en_curso else "normal")
        self._entry_precio.configure(state="disabled" if en_curso else "normal")
        self._entry_premio.configure(state="disabled" if en_curso else "normal")
        self._btn_aplicar_montos.configure(state="disabled" if en_curso else "normal")

        # Resaltar Nueva Ronda si la partida ya terminó y quedó historial en pantalla
        termino_ronda = (not en_curso) and len(self._servidor.gestor.get_historial_ordenado()) > 0
        if termino_ronda:
            self._btn_nueva_ronda.configure(
                fg_color=tema.ACCENT_BLUE,
                hover_color="#2563EB",
                border_color=tema.ACCENT_CYAN,
                text_color="#FFFFFF",
            )
        else:
            self._btn_nueva_ronda.configure(
                fg_color=tema.BG_GHOST,
                hover_color=tema.BG_HOVER,
                border_color=tema.BORDER_STRONG,
                text_color=tema.TEXT_SECONDARY,
            )

    def actualizar_jugadores(self) -> None:
        for widget in self._lista_jugadores.winfo_children():
            widget.destroy()

        usuarios = self._servidor.obtener_usuarios_conectados()
        self._lbl_total_jugadores.configure(text=str(len(usuarios)))

        if not usuarios:
            ctk.CTkLabel(
                self._lista_jugadores,
                text="Sin jugadores conectados",
                font=tema.fuente(11),
                text_color=tema.TEXT_DIM,
            ).pack(pady=18)
            return

        for usuario in usuarios:
            cartones = self._servidor.contar_cartones_usuario(usuario.id)
            fila = ctk.CTkFrame(
                self._lista_jugadores,
                fg_color=tema.BG_PANEL,
                border_color=tema.BORDER_SUBTLE,
                border_width=1,
                corner_radius=6,
            )
            fila.pack(fill="x", pady=3, padx=2)
            fila.grid_columnconfigure(0, weight=1)

            izq = ctk.CTkFrame(fila, fg_color="transparent")
            izq.grid(row=0, column=0, sticky="w", padx=10, pady=6)

            ctk.CTkLabel(
                izq,
                text=usuario.nombre,
                font=tema.fuente(12, negrita=True),
                text_color=tema.TEXT_PRIMARY,
            ).pack(anchor="w")

            ctk.CTkLabel(
                izq,
                text=f"ID: {usuario.id}  |  Cartones: {cartones}/4",
                font=tema.fuente(10, mono=True),
                text_color=tema.TEXT_MUTED,
            ).pack(anchor="w")

            ctk.CTkLabel(
                fila,
                text=f"${usuario.saldo:.2f}",
                font=tema.fuente(12, negrita=True, mono=True),
                text_color=tema.ACCENT_GOLD,
            ).grid(row=0, column=1, sticky="e", padx=10)

    def agregar_log(self, mensaje: str) -> None:
        hora = datetime.now().strftime("%H:%M:%S")
        self._txt_log.configure(state="normal")
        self._txt_log.insert("end", f"[{hora}] {mensaje}\n")
        self._txt_log.see("end")
        self._txt_log.configure(state="disabled")
