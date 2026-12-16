"""Ventana principal del servidor."""

import sqlite3
from functools import partial
from pathlib import Path
from queue import SimpleQueue
from tkinter import messagebox
from typing import Optional

import customtkinter as ctk

from servidor_py.bd.conexion_sqlite import ConexionSQLite
from servidor_py.bd.usuario_dao import UsuarioDAO
from servidor_py.red.servidor_tcp import ServidorTCP
from servidor_py.ui import tema
from servidor_py.ui.panel_control import PanelControl
from servidor_py.ui.panel_usuarios import PanelUsuarios


class ServidorApp(ctk.CTk):
    def __init__(self) -> None:
        tema.configurar_tema()
        super().__init__()

        ConexionSQLite.inicializar_bd()
        self._dao = UsuarioDAO()
        self._servidor: Optional[ServidorTCP] = None
        self._panel_control: Optional[PanelControl] = None
        self._panel_usuarios: Optional[PanelUsuarios] = None
        self._events = SimpleQueue()

        # Crear admin por defecto si la base de datos esta vacia
        ServidorTCP().inicializar_admin_por_defecto()

        self.title("Bingo LAN - Consola de Administración")
        self.configure(fg_color=tema.BG_ROOT)
        self.protocol("WM_DELETE_WINDOW", self._al_cerrar)

        self._contenedor = ctk.CTkFrame(self, fg_color=tema.BG_ROOT)
        self._contenedor.pack(fill="both", expand=True)

        self._mostrar_login_admin()

    def _limpiar_contenedor(self) -> None:
        for widget in self._contenedor.winfo_children():
            widget.destroy()

    def _mostrar_login_admin(self) -> None:
        self._limpiar_contenedor()
        self.geometry("460x500")
        self.minsize(420, 460)

        wrapper = ctk.CTkFrame(self._contenedor, fg_color=tema.BG_ROOT)
        wrapper.pack(fill="both", expand=True, padx=32, pady=32)

        card = ctk.CTkFrame(
            wrapper,
            fg_color=tema.BG_CARD,
            border_color=tema.BORDER_CARD,
            border_width=1,
            corner_radius=10,
        )
        card.pack(expand=True, fill="x")

        ctk.CTkLabel(
            card,
            text="BINGO LAN",
            font=tema.fuente(11, negrita=True),
            text_color=tema.ACCENT_CYAN,
        ).pack(anchor="w", padx=24, pady=(24, 2))

        ctk.CTkLabel(
            card,
            text="Acceso de Administrador",
            font=tema.fuente(22, negrita=True),
            text_color=tema.TEXT_PRIMARY,
        ).pack(anchor="w", padx=24, pady=(0, 4))

        ctk.CTkLabel(
            card,
            text="Autenticación requerida para iniciar el servidor TCP.",
            font=tema.fuente(12),
            text_color=tema.TEXT_MUTED,
        ).pack(anchor="w", padx=24, pady=(0, 18))

        self._entry_admin_id = self._campo_login(card, "ID de administrador", "admin")
        self._entry_admin_pass = self._campo_login(card, "Contraseña", "", ocultar=True)
        self._entry_puerto = self._campo_login(card, "Puerto TCP", "5000")

        self._lbl_login_error = ctk.CTkLabel(
            card,
            text="",
            font=tema.fuente(11),
            text_color=tema.ACCENT_ROSE,
        )
        self._lbl_login_error.pack(anchor="w", padx=24, pady=(4, 8))

        ctk.CTkButton(
            card,
            text="Iniciar Servidor",
            command=self._intentar_login_admin,
            fg_color=tema.ACCENT_BLUE,
            hover_color="#2563EB",
            text_color=tema.TEXT_PRIMARY,
            font=tema.fuente(13, negrita=True),
            corner_radius=6,
            height=40,
        ).pack(fill="x", padx=24, pady=(0, 16))

        # Nota de credenciales iniciales
        ctk.CTkFrame(card, fg_color=tema.BORDER_SUBTLE, height=1).pack(
            fill="x", padx=24, pady=(2, 10)
        )
        ctk.CTkLabel(
            card,
            text="Credenciales iniciales por defecto: admin / admin123",
            font=tema.fuente(10),
            text_color=tema.TEXT_MUTED,
        ).pack(anchor="w", padx=24, pady=(0, 18))

        self._entry_admin_pass.bind("<Return>", lambda _e: self._intentar_login_admin())
        self._entry_puerto.bind("<Return>", lambda _e: self._intentar_login_admin())
        self._entry_admin_pass.focus_set()

    def _campo_login(
        self,
        parent: ctk.CTkFrame,
        etiqueta: str,
        valor_inicial: str,
        ocultar: bool = False,
    ) -> ctk.CTkEntry:
        ctk.CTkLabel(
            parent,
            text=etiqueta,
            font=tema.fuente(11),
            text_color=tema.TEXT_MUTED,
        ).pack(anchor="w", padx=24, pady=(4, 3))

        entry = ctk.CTkEntry(
            parent,
            fg_color=tema.BG_INPUT,
            border_color=tema.BORDER_STRONG,
            text_color=tema.TEXT_PRIMARY,
            font=tema.fuente(12),
            show="*" if ocultar else "",
            height=36,
        )
        if valor_inicial:
            entry.insert(0, valor_inicial)
        entry.pack(fill="x", padx=24, pady=(0, 6))
        return entry

    def _intentar_login_admin(self) -> None:
        id_usuario = self._entry_admin_id.get().strip()
        password = self._entry_admin_pass.get().strip()
        puerto_txt = self._entry_puerto.get().strip()

        try:
            puerto = int(puerto_txt)
            if not (1024 <= puerto <= 65535):
                raise ValueError
        except ValueError:
            self._lbl_login_error.configure(text="Puerto inválido. Use un valor entre 1024 y 65535.")
            return

        usuario = self._dao.validar_login(id_usuario, password)
        if usuario is None:
            self._lbl_login_error.configure(text="ID o contraseña incorrectos.")
            return
        if not usuario.es_admin:
            self._lbl_login_error.configure(text="Acceso denegado: la cuenta no es administrador.")
            return

        servidor = ServidorTCP(
            host="0.0.0.0",
            puerto=puerto,
            on_log=lambda msg: self._events.put(partial(self._manejar_log, msg)),
            on_clientes_cambio=lambda: self._events.put(self._manejar_cambio_clientes),
            on_ganador=lambda info: self._events.put(partial(self._manejar_ganador, info)),
        )
        try:
            servidor.iniciar()
        except (sqlite3.Error, KeyError, ValueError):
            self._lbl_login_error.configure(text="No se pudo recuperar la partida guardada.")
            return
        except OSError as exc:
            self._lbl_login_error.configure(text=f"No se pudo abrir el puerto {puerto}: {exc}")
            return

        self._servidor = servidor
        self._mostrar_dashboard()
        self._process_events()

    def _process_events(self) -> None:
        # Socket threads must never wait for the window while holding the round lock.
        while not self._events.empty():
            callback = self._events.get()
            callback()
        self.after(50, self._process_events)

    def _mostrar_dashboard(self) -> None:
        assert self._servidor is not None
        self._limpiar_contenedor()
        self.geometry("1160x700")
        self.minsize(980, 620)

        # Barra superior
        navbar = ctk.CTkFrame(
            self._contenedor,
            fg_color=tema.BG_PANEL,
            corner_radius=0,
            height=62,
        )
        navbar.pack(fill="x")
        navbar.pack_propagate(False)

        ctk.CTkFrame(self._contenedor, fg_color=tema.BORDER_SUBTLE, height=1).pack(fill="x")

        marca = ctk.CTkFrame(navbar, fg_color="transparent")
        marca.pack(side="left", padx=(20, 18), pady=10)

        ctk.CTkLabel(
            marca,
            text="BINGO LAN",
            font=tema.fuente(15, negrita=True),
            text_color=tema.TEXT_PRIMARY,
        ).pack(anchor="w")
        ctk.CTkLabel(
            marca,
            text="CENTRO DE CONTROL",
            font=tema.fuente(9, negrita=True),
            text_color=tema.ACCENT_CYAN,
        ).pack(anchor="w")

        ips_lan = tema.obtener_ips_lan()
        ip_lan = ips_lan[0]
        self._lbl_kpi_estado = self._bloque_kpi(navbar, "ESTADO", "EN ESPERA", tema.TEXT_PRIMARY)
        self._lbl_kpi_lan = self._bloque_kpi(
            navbar, "DIRECCIÓN LAN", f"{ip_lan}:{self._servidor.puerto}", tema.ACCENT_CYAN
        )
        self._lbl_kpi_conectados = self._bloque_kpi(navbar, "CONECTADOS", "0", tema.TEXT_PRIMARY)
        self._lbl_kpi_premio = self._bloque_kpi(
            navbar, "PREMIO", f"${self._servidor.premio_partida:.2f}", tema.ACCENT_GOLD
        )

        # Boton para detener el servidor
        ctk.CTkButton(
            navbar,
            text="Detener y Salir",
            command=self._al_cerrar,
            fg_color=tema.BG_GHOST,
            hover_color=tema.ACCENT_RED,
            border_color=tema.BORDER_STRONG,
            border_width=1,
            text_color=tema.TEXT_SECONDARY,
            font=tema.fuente(12, negrita=True),
            corner_radius=6,
            width=132,
            height=34,
        ).pack(side="right", padx=20)

        # Pestanas de navegacion
        barra_tabs = ctk.CTkFrame(
            self._contenedor,
            fg_color=tema.BG_PANEL,
            corner_radius=0,
            height=42,
        )
        barra_tabs.pack(fill="x")
        barra_tabs.pack_propagate(False)

        self._tab_botones: dict[str, ctk.CTkButton] = {}
        self._tab_indicadores: dict[str, ctk.CTkFrame] = {}
        self._tab_vistas: dict[str, ctk.CTkFrame] = {}

        tabs_inner = ctk.CTkFrame(barra_tabs, fg_color="transparent")
        tabs_inner.pack(side="left", padx=20, fill="y")

        for clave, titulo in (
            ("control", "Control de Partida"),
            ("usuarios", "Usuarios y Saldos"),
        ):
            col_tab = ctk.CTkFrame(tabs_inner, fg_color="transparent")
            col_tab.pack(side="left", fill="y", padx=(0, 6))

            btn = ctk.CTkButton(
                col_tab,
                text=titulo,
                command=lambda k=clave: self._seleccionar_tab(k),
                fg_color="transparent",
                hover_color=tema.BG_HOVER,
                text_color=tema.TEXT_MUTED,
                font=tema.fuente(12, negrita=True),
                corner_radius=4,
                height=36,
                width=155,
            )
            btn.pack(side="top", pady=(3, 1))

            ind = ctk.CTkFrame(
                col_tab,
                fg_color="transparent",
                height=2,
                corner_radius=0,
            )
            ind.pack(side="bottom", fill="x")

            self._tab_botones[clave] = btn
            self._tab_indicadores[clave] = ind

        ctk.CTkFrame(self._contenedor, fg_color=tema.BORDER_SUBTLE, height=1).pack(fill="x")

        # Contenido principal
        zona_contenido = ctk.CTkFrame(self._contenedor, fg_color=tema.BG_ROOT, corner_radius=0)
        zona_contenido.pack(fill="both", expand=True, padx=16, pady=(12, 14))

        self._panel_control = PanelControl(
            zona_contenido,
            servidor=self._servidor,
            on_estado_cambio=self._actualizar_telemetria,
        )
        self._panel_usuarios = PanelUsuarios(
            zona_contenido,
            servidor=self._servidor,
            on_log=self._manejar_log,
        )
        self._tab_vistas["control"] = self._panel_control
        self._tab_vistas["usuarios"] = self._panel_usuarios
        self._seleccionar_tab("control")

        self._panel_control.agregar_log(
            f"Servidor activo. IPs LAN detectadas ({self._servidor.puerto}): {', '.join(ips_lan)}"
        )
        self._actualizar_telemetria()

    def _seleccionar_tab(self, clave: str) -> None:
        for k, vista in self._tab_vistas.items():
            if k == clave:
                vista.pack(fill="both", expand=True)
                self._tab_botones[k].configure(
                    text_color=tema.TEXT_PRIMARY,
                    fg_color=tema.BG_CARD,
                )
                self._tab_indicadores[k].configure(fg_color=tema.ACCENT_CYAN)
            else:
                vista.pack_forget()
                self._tab_botones[k].configure(
                    text_color=tema.TEXT_MUTED,
                    fg_color="transparent",
                )
                self._tab_indicadores[k].configure(fg_color="transparent")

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

    def _actualizar_telemetria(self) -> None:
        if not self._servidor:
            return
        en_curso = self._servidor.gestor.is_partida_en_curso()
        if en_curso:
            self._lbl_kpi_estado.configure(text="EN CURSO", text_color=tema.ACCENT_EMERALD)
        else:
            self._lbl_kpi_estado.configure(text="EN ESPERA", text_color=tema.TEXT_SECONDARY)

        conectados = len(self._servidor.obtener_usuarios_conectados())
        self._lbl_kpi_conectados.configure(text=str(conectados))
        self._lbl_kpi_premio.configure(text=f"${self._servidor.premio_partida:.2f}")

    def _manejar_log(self, mensaje: str) -> None:
        if self._panel_control:
            self._panel_control.agregar_log(mensaje)

    def _manejar_cambio_clientes(self) -> None:
        self._actualizar_telemetria()
        if self._panel_control:
            self._panel_control.actualizar_jugadores()
        if self._panel_usuarios:
            self._panel_usuarios.refrescar_tabla()

    def _manejar_ganador(self, info: dict) -> None:
        self._actualizar_telemetria()
        if self._panel_control:
            self._panel_control.actualizar_controles()
            self._panel_control.actualizar_jugadores()
        if self._panel_usuarios:
            self._panel_usuarios.refrescar_tabla()

        messagebox.showinfo(
            "Ganador confirmado",
            f"Jugador: {info.get('nombre', '')} ({info.get('id', '')})\n"
            f"Cartón ganador: {info.get('serial', '')}\n"
            f"Premio acreditado: ${float(info.get('premio', 0.0)):.2f}",
        )

    def _al_cerrar(self) -> None:
        if self._servidor is not None:
            self._servidor.detener()
            self._servidor = None
        ConexionSQLite.cerrar_conexion()
        self.destroy()


def main() -> None:
    try:
        app = ServidorApp()
    except sqlite3.Error as error:
        ConexionSQLite.cerrar_conexion()
        messagebox.showerror(
            "No se pudo iniciar el servidor",
            f"No se pudo preparar la base de datos en {Path(ConexionSQLite.URL_BD).absolute()}.\n\n"
            "Comprueba que puedes escribir en esa carpeta y que otro servidor no esté usando la base.\n"
            f"Detalle de SQLite: {error}",
        )
        raise SystemExit(1) from error
    app.mainloop()


if __name__ == "__main__":
    main()
