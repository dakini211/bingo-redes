"""Ventana principal del cliente."""

import threading
from typing import Optional

import customtkinter as ctk

from comun_py.modelo import Usuario
from comun_py.protocolo import Mensaje, TipoMensaje
from cliente_py.red.cliente_tcp import ClienteTCP
from cliente_py.ui import tema
from cliente_py.ui.arena_jugador import ArenaJugador


class ClienteApp(ctk.CTk):
    def __init__(self) -> None:
        tema.configurar_tema()
        super().__init__()

        self._cliente: Optional[ClienteTCP] = None
        self._arena: Optional[ArenaJugador] = None
        self._conectando = False

        self.title("Bingo LAN - Jugador")
        self.configure(fg_color=tema.BG_ROOT)
        self.protocol("WM_DELETE_WINDOW", self._al_cerrar)

        self._contenedor = ctk.CTkFrame(self, fg_color=tema.BG_ROOT)
        self._contenedor.pack(fill="both", expand=True)

        self._mostrar_login()

    def _limpiar_contenedor(self) -> None:
        if self._arena is not None:
            self._arena.cancelar_temporizadores()
            self._arena = None
        for widget in self._contenedor.winfo_children():
            widget.destroy()

    def _mostrar_login(self, mensaje_error: str = "") -> None:
        self._limpiar_contenedor()
        self.geometry("460x560")
        self.minsize(420, 520)

        wrapper = ctk.CTkFrame(self._contenedor, fg_color=tema.BG_ROOT)
        wrapper.pack(fill="both", expand=True, padx=32, pady=28)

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
            text="Conexión de Jugador",
            font=tema.fuente(22, negrita=True),
            text_color=tema.TEXT_PRIMARY,
        ).pack(anchor="w", padx=24, pady=(0, 4))

        ctk.CTkLabel(
            card,
            text="Conéctate al servidor de red local con tu cuenta.",
            font=tema.fuente(12),
            text_color=tema.TEXT_MUTED,
        ).pack(anchor="w", padx=24, pady=(0, 16))

        # IP y puerto del servidor
        fila_red = ctk.CTkFrame(card, fg_color="transparent")
        fila_red.pack(fill="x", padx=24, pady=(0, 6))
        fila_red.grid_columnconfigure(0, weight=7)
        fila_red.grid_columnconfigure(1, weight=3)

        c_ip = ctk.CTkFrame(fila_red, fg_color="transparent")
        c_ip.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        ctk.CTkLabel(
            c_ip, text="IP del servidor", font=tema.fuente(11), text_color=tema.TEXT_MUTED
        ).pack(anchor="w", pady=(0, 3))
        self._entry_ip = ctk.CTkEntry(
            c_ip,
            fg_color=tema.BG_INPUT,
            border_color=tema.BORDER_STRONG,
            text_color=tema.TEXT_PRIMARY,
            font=tema.fuente(12, mono=True),
            height=36,
        )
        self._entry_ip.insert(0, "127.0.0.1")
        self._entry_ip.pack(fill="x")

        c_puerto = ctk.CTkFrame(fila_red, fg_color="transparent")
        c_puerto.grid(row=0, column=1, sticky="ew")
        ctk.CTkLabel(
            c_puerto, text="Puerto", font=tema.fuente(11), text_color=tema.TEXT_MUTED
        ).pack(anchor="w", pady=(0, 3))
        self._entry_puerto = ctk.CTkEntry(
            c_puerto,
            fg_color=tema.BG_INPUT,
            border_color=tema.BORDER_STRONG,
            text_color=tema.TEXT_PRIMARY,
            font=tema.fuente(12, mono=True),
            height=36,
        )
        self._entry_puerto.insert(0, "5000")
        self._entry_puerto.pack(fill="x")

        self._entry_id = self._campo_login(card, "ID de jugador", "")
        self._entry_pass = self._campo_login(card, "Contraseña", "", ocultar=True)

        self._lbl_error = ctk.CTkLabel(
            card,
            text=mensaje_error,
            font=tema.fuente(11),
            text_color=tema.ACCENT_ROSE,
            wraplength=360,
            justify="left",
        )
        self._lbl_error.pack(anchor="w", padx=24, pady=(4, 8))

        self._btn_conectar = ctk.CTkButton(
            card,
            text="Conectar y Entrar",
            command=self._iniciar_conexion,
            fg_color=tema.ACCENT_BLUE,
            hover_color="#2563EB",
            text_color="#FFFFFF",
            text_color_disabled="#94A3B8",
            font=tema.fuente(13, negrita=True),
            corner_radius=6,
            height=40,
        )
        self._btn_conectar.pack(fill="x", padx=24, pady=(0, 16))

        # Nota de cifrado
        ctk.CTkFrame(card, fg_color=tema.BORDER_SUBTLE, height=1).pack(
            fill="x", padx=24, pady=(2, 10)
        )
        ctk.CTkLabel(
            card,
            text="ID y contraseña cifrados con AES-128",
            font=tema.fuente(10),
            text_color=tema.TEXT_MUTED,
        ).pack(anchor="w", padx=24, pady=(0, 18))

        self._entry_pass.bind("<Return>", lambda _e: self._iniciar_conexion())
        self._entry_id.focus_set()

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

    def _iniciar_conexion(self) -> None:
        if self._conectando:
            return

        ip = self._entry_ip.get().strip()
        puerto_txt = self._entry_puerto.get().strip()
        id_usuario = self._entry_id.get().strip()
        password = self._entry_pass.get().strip()

        if not ip or not id_usuario or not password:
            self._lbl_error.configure(text="Completa IP, ID de jugador y contraseña.")
            return

        try:
            puerto = int(puerto_txt)
            if not (1024 <= puerto <= 65535):
                raise ValueError
        except ValueError:
            self._lbl_error.configure(text="Puerto inválido. Debe estar entre 1024 y 65535.")
            return

        self._conectando = True
        self._lbl_error.configure(text="Conectando con el servidor...", text_color=tema.TEXT_MUTED)
        self._btn_conectar.configure(state="disabled")

        threading.Thread(
            target=self._hilo_conectar,
            args=(ip, puerto, id_usuario, password),
            daemon=True,
        ).start()

    def _hilo_conectar(self, ip: str, puerto: int, id_usuario: str, password: str) -> None:
        cliente = ClienteTCP(
            on_mensaje=lambda msg: self.after(0, lambda c=cliente, m=msg: self._manejar_mensaje(c, m)),
            on_desconexion=lambda mot: self.after(0, lambda c=cliente, r=mot: self._manejar_desconexion(c, r)),
        )
        try:
            cliente.conectar(ip, puerto, timeout=5.0)
            self._cliente = cliente
            if not cliente.enviar_login(id_usuario, password):
                raise OSError("No se pudieron enviar las credenciales al servidor.")
        except Exception as exc:
            cliente.desconectar()
            self.after(0, lambda e=str(exc): self._fallo_conexion(f"Error de conexión: {e}"))

    def _fallo_conexion(self, detalle: str) -> None:
        self._conectando = False
        self._cliente = None
        if hasattr(self, "_lbl_error") and self._lbl_error.winfo_exists():
            self._lbl_error.configure(text=detalle, text_color=tema.ACCENT_ROSE)
        if hasattr(self, "_btn_conectar") and self._btn_conectar.winfo_exists():
            self._btn_conectar.configure(state="normal")

    def _mostrar_arena(self, usuario: Usuario) -> None:
        assert self._cliente is not None
        self._conectando = False
        self._limpiar_contenedor()
        self.geometry("1160x700")
        self.minsize(980, 620)

        self._arena = ArenaJugador(
            self._contenedor,
            cliente=self._cliente,
            usuario=usuario,
            on_desconectar=self._desconectar_manual,
        )
        self._arena.pack(fill="both", expand=True)

    def _manejar_mensaje(self, cliente: ClienteTCP, mensaje: Mensaje) -> None:
        if self._cliente is not cliente:
            return
        tipo = mensaje.tipo
        datos = mensaje.obtener_datos()

        if tipo == TipoMensaje.LOGIN_OK:
            usuario = Usuario.desde_dict(datos)
            self._mostrar_arena(usuario)
            return

        if tipo == TipoMensaje.LOGIN_ERROR:
            motivo = (datos or {}).get("mensaje", "Credenciales inválidas")
            if self._cliente:
                self._cliente.desconectar()
                self._cliente = None
            self._fallo_conexion(motivo)
            return

        if self._arena is None:
            return

        if tipo == TipoMensaje.CARTONES_ASIGNADOS:
            self._arena.manejar_cartones_asignados(datos or [])
        elif tipo == TipoMensaje.ACTUALIZAR_SALDO:
            self._arena.manejar_actualizar_saldo(float((datos or {}).get("saldo", 0.0)))
        elif tipo == TipoMensaje.INICIO_JUEGO:
            self._arena.manejar_inicio_juego(datos or {})
        elif tipo == TipoMensaje.BOLITA:
            self._arena.manejar_bolita(datos or {})
        elif tipo == TipoMensaje.GANADOR:
            self._arena.manejar_ganador(datos or {})
        elif tipo == TipoMensaje.NUEVA_RONDA:
            self._arena.manejar_nueva_ronda(datos or {})
        elif tipo == TipoMensaje.CONFIG_PARTIDA:
            self._arena.manejar_config_partida(datos or {})
        elif tipo == TipoMensaje.BINGO_INVALIDO:
            self._arena.manejar_bingo_invalido((datos or {}).get("mensaje", "Bingo inválido"))
        elif tipo == TipoMensaje.ERROR:
            self._arena.manejar_error((datos or {}).get("mensaje", "Error del servidor"))

    def _manejar_desconexion(self, cliente: ClienteTCP, motivo: str) -> None:
        if self._cliente is not cliente:
            return
        self._cliente = None
        self._conectando = False
        if self._arena is not None:
            self._mostrar_login(f"Desconectado del servidor: {motivo}")
        else:
            self._fallo_conexion(f"Desconectado del servidor: {motivo}")

    def _desconectar_manual(self) -> None:
        if self._cliente is not None:
            self._cliente.desconectar()
            self._cliente = None
        self._mostrar_login("Sesión cerrada correctamente.")

    def _al_cerrar(self) -> None:
        if self._arena is not None:
            self._arena.cancelar_temporizadores()
        if self._cliente is not None:
            self._cliente.desconectar()
            self._cliente = None
        self.destroy()


def main() -> None:
    app = ClienteApp()
    app.mainloop()


if __name__ == "__main__":
    main()
