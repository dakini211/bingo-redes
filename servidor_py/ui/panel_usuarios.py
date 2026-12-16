"""Panel de usuarios y saldos del servidor."""

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable, Optional

import customtkinter as ctk

from comun_py.modelo import Usuario
from servidor_py.money import cents
from servidor_py.red.servidor_tcp import ServidorTCP
from servidor_py.ui import tema


class PanelUsuarios(ctk.CTkFrame):
    def __init__(
        self,
        master: ctk.CTkBaseClass,
        servidor: ServidorTCP,
        on_log: Callable[[str], None],
    ) -> None:
        super().__init__(master, fg_color=tema.BG_ROOT)
        self._servidor = servidor
        self._on_log = on_log
        self._usuario_seleccionado: Optional[str] = None

        self._configurar_estilo_tabla()
        self._construir()
        self.refrescar_tabla()

    def _configurar_estilo_tabla(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "Bingo.Treeview",
            background=tema.BG_INPUT,
            foreground=tema.TEXT_SECONDARY,
            fieldbackground=tema.BG_INPUT,
            borderwidth=0,
            rowheight=30,
            font=(tema.FONT_FAMILY, 10),
        )
        style.configure(
            "Bingo.Treeview.Heading",
            background=tema.BG_PANEL,
            foreground=tema.TEXT_MUTED,
            borderwidth=0,
            relief="flat",
            font=(tema.FONT_FAMILY, 10, "bold"),
        )
        style.map(
            "Bingo.Treeview",
            background=[("selected", tema.BG_HOVER)],
            foreground=[("selected", tema.TEXT_PRIMARY)],
        )
        style.map(
            "Bingo.Treeview.Heading",
            background=[("active", tema.BG_CARD)],
        )

    def _construir(self) -> None:
        self.grid_columnconfigure(0, weight=6)
        self.grid_columnconfigure(1, weight=4)
        self.grid_rowconfigure(0, weight=1)

        # Tabla de usuarios
        card_tabla = ctk.CTkFrame(
            self,
            fg_color=tema.BG_CARD,
            border_color=tema.BORDER_CARD,
            border_width=1,
            corner_radius=8,
        )
        card_tabla.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        card_tabla.grid_rowconfigure(1, weight=1)
        card_tabla.grid_columnconfigure(0, weight=1)

        cabecera = ctk.CTkFrame(card_tabla, fg_color="transparent")
        cabecera.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 8))

        ctk.CTkLabel(
            cabecera,
            text="DIRECTORIO DE USUARIOS",
            font=tema.fuente(11, negrita=True),
            text_color=tema.TEXT_MUTED,
        ).pack(side="left")

        ctk.CTkButton(
            cabecera,
            text="Actualizar Lista",
            command=self.refrescar_tabla,
            fg_color=tema.BG_GHOST,
            hover_color=tema.BG_HOVER,
            border_color=tema.BORDER_STRONG,
            border_width=1,
            text_color=tema.TEXT_SECONDARY,
            font=tema.fuente(11, negrita=True),
            corner_radius=6,
            width=120,
            height=28,
        ).pack(side="right")

        cont_tabla = ctk.CTkFrame(
            card_tabla,
            fg_color=tema.BG_INPUT,
            border_color=tema.BORDER_SUBTLE,
            border_width=1,
            corner_radius=6,
        )
        cont_tabla.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        cont_tabla.grid_rowconfigure(0, weight=1)
        cont_tabla.grid_columnconfigure(0, weight=1)

        columnas = ("id", "nombre", "telefono", "saldo", "rol", "estado")
        self._tabla = ttk.Treeview(
            cont_tabla,
            columns=columnas,
            show="headings",
            style="Bingo.Treeview",
            selectmode="browse",
        )
        encabezados = {
            "id": ("ID", 95, "w"),
            "nombre": ("Nombre", 150, "w"),
            "telefono": ("Teléfono", 110, "w"),
            "saldo": ("Saldo ($)", 90, "e"),
            "rol": ("Rol", 80, "center"),
            "estado": ("Estado", 95, "center"),
        }
        for col, (texto, ancho, anchor) in encabezados.items():
            self._tabla.heading(col, text=texto)
            self._tabla.column(col, width=ancho, anchor=anchor)

        scroll = ttk.Scrollbar(cont_tabla, orient="vertical", command=self._tabla.yview)
        self._tabla.configure(yscrollcommand=scroll.set)

        self._tabla.grid(row=0, column=0, sticky="nsew", padx=(4, 0), pady=4)
        scroll.grid(row=0, column=1, sticky="ns", pady=4, padx=(0, 2))
        self._tabla.bind("<<TreeviewSelect>>", self._al_seleccionar_fila)

        # Formulario y ajustes de saldo
        col_der = ctk.CTkFrame(self, fg_color="transparent")
        col_der.grid(row=0, column=1, sticky="nsew")
        col_der.grid_columnconfigure(0, weight=1)

        self._construir_formulario(col_der)
        self._construir_caja_saldo(col_der)

    def _construir_formulario(self, parent: ctk.CTkFrame) -> None:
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
            text="DATOS DEL USUARIO",
            font=tema.fuente(11, negrita=True),
            text_color=tema.TEXT_MUTED,
        ).pack(anchor="w", padx=14, pady=(12, 8))

        campos = ctk.CTkFrame(card, fg_color="transparent")
        campos.pack(fill="x", padx=14)
        campos.grid_columnconfigure(0, weight=1)
        campos.grid_columnconfigure(1, weight=1)

        self._entry_id = self._crear_campo(campos, "ID de usuario", 0, 0)
        self._entry_nombre = self._crear_campo(campos, "Nombre completo", 0, 1)
        self._entry_telefono = self._crear_campo(campos, "Teléfono", 1, 0)
        self._entry_saldo = self._crear_campo(campos, "Saldo ($)", 1, 1)
        self._entry_password = self._crear_campo(
            campos, "Contraseña (opcional al editar)", 2, 0, ocultar=True
        )

        self._var_admin = ctk.BooleanVar(value=False)
        self._chk_admin = ctk.CTkCheckBox(
            campos,
            text="Es Administrador",
            variable=self._var_admin,
            font=tema.fuente(11),
            text_color=tema.TEXT_SECONDARY,
            fg_color=tema.ACCENT_BLUE,
            border_color=tema.BORDER_STRONG,
        )
        self._chk_admin.grid(row=2, column=1, sticky="sw", padx=6, pady=(24, 6))

        botones = ctk.CTkFrame(card, fg_color="transparent")
        botones.pack(fill="x", padx=14, pady=(12, 14))
        botones.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            botones,
            text="Registrar",
            command=self._registrar,
            fg_color=tema.ACCENT_EMERALD,
            hover_color="#059669",
            text_color=tema.BG_ROOT,
            font=tema.fuente(12, negrita=True),
            corner_radius=6,
            height=34,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6), pady=(0, 6))

        ctk.CTkButton(
            botones,
            text="Actualizar",
            command=self._actualizar,
            fg_color=tema.ACCENT_BLUE,
            hover_color="#2563EB",
            text_color=tema.TEXT_PRIMARY,
            font=tema.fuente(12, negrita=True),
            corner_radius=6,
            height=34,
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0), pady=(0, 6))

        ctk.CTkButton(
            botones,
            text="Eliminar",
            command=self._eliminar,
            fg_color=tema.BG_GHOST,
            hover_color=tema.ACCENT_RED,
            border_color=tema.BORDER_STRONG,
            border_width=1,
            text_color=tema.TEXT_SECONDARY,
            font=tema.fuente(12, negrita=True),
            corner_radius=6,
            height=32,
        ).grid(row=1, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            botones,
            text="Limpiar",
            command=self._limpiar_formulario,
            fg_color=tema.BG_GHOST,
            hover_color=tema.BG_HOVER,
            border_color=tema.BORDER_STRONG,
            border_width=1,
            text_color=tema.TEXT_MUTED,
            font=tema.fuente(12),
            corner_radius=6,
            height=32,
        ).grid(row=1, column=1, sticky="ew", padx=(6, 0))

    def _construir_caja_saldo(self, parent: ctk.CTkFrame) -> None:
        card = ctk.CTkFrame(
            parent,
            fg_color=tema.BG_CARD,
            border_color=tema.BORDER_CARD,
            border_width=1,
            corner_radius=8,
        )
        card.grid(row=1, column=0, sticky="ew")

        ctk.CTkLabel(
            card,
            text="CAJA EN VIVO (COBRAR / PAGAR)",
            font=tema.fuente(11, negrita=True),
            text_color=tema.TEXT_MUTED,
        ).pack(anchor="w", padx=14, pady=(12, 4))

        self._lbl_objetivo_saldo = ctk.CTkLabel(
            card,
            text="Seleccione un usuario en la tabla",
            font=tema.fuente(12, negrita=True),
            text_color=tema.ACCENT_GOLD,
        )
        self._lbl_objetivo_saldo.pack(anchor="w", padx=14, pady=(0, 8))

        ctk.CTkLabel(
            card,
            text="Monto de operación ($)",
            font=tema.fuente(11),
            text_color=tema.TEXT_MUTED,
        ).pack(anchor="w", padx=14, pady=(0, 3))

        self._entry_monto = ctk.CTkEntry(
            card,
            placeholder_text="Ej. 25.00",
            fg_color=tema.BG_INPUT,
            border_color=tema.BORDER_STRONG,
            text_color=tema.TEXT_PRIMARY,
            font=tema.fuente(12, mono=True),
            height=34,
        )
        self._entry_monto.pack(fill="x", padx=14, pady=(0, 10))

        fila_btn = ctk.CTkFrame(card, fg_color="transparent")
        fila_btn.pack(fill="x", padx=14, pady=(0, 14))
        fila_btn.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            fila_btn,
            text="+ Pagar / Abonar",
            command=lambda: self._ajustar_saldo(1.0),
            fg_color=tema.ACCENT_EMERALD,
            hover_color="#059669",
            text_color=tema.BG_ROOT,
            font=tema.fuente(12, negrita=True),
            corner_radius=6,
            height=36,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ctk.CTkButton(
            fila_btn,
            text="- Cobrar / Retirar",
            command=lambda: self._ajustar_saldo(-1.0),
            fg_color=tema.ACCENT_ROSE,
            hover_color="#E11D48",
            text_color=tema.TEXT_PRIMARY,
            font=tema.fuente(12, negrita=True),
            corner_radius=6,
            height=36,
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))

    def _crear_campo(
        self,
        parent: ctk.CTkFrame,
        etiqueta: str,
        fila: int,
        col: int,
        ocultar: bool = False,
    ) -> ctk.CTkEntry:
        cont = ctk.CTkFrame(parent, fg_color="transparent")
        cont.grid(row=fila, column=col, sticky="ew", padx=4, pady=4)

        ctk.CTkLabel(
            cont,
            text=etiqueta,
            font=tema.fuente(10),
            text_color=tema.TEXT_MUTED,
        ).pack(anchor="w", pady=(0, 2))

        entry = ctk.CTkEntry(
            cont,
            fg_color=tema.BG_INPUT,
            border_color=tema.BORDER_STRONG,
            text_color=tema.TEXT_PRIMARY,
            font=tema.fuente(12),
            show="*" if ocultar else "",
            height=32,
        )
        entry.pack(fill="x")
        return entry

    def refrescar_tabla(self) -> None:
        conectados = {u.id for u in self._servidor.obtener_usuarios_conectados()}
        for item in self._tabla.get_children():
            self._tabla.delete(item)

        for u in self._servidor.dao.listar_usuarios():
            rol = "Admin" if u.es_admin else "Jugador"
            estado = "En línea" if u.id in conectados else "Desconectado"
            self._tabla.insert(
                "",
                "end",
                iid=u.id,
                values=(u.id, u.nombre, u.telefono, f"{u.saldo:.2f}", rol, estado),
            )

        if self._usuario_seleccionado and self._tabla.exists(self._usuario_seleccionado):
            self._tabla.selection_set(self._usuario_seleccionado)

    def _al_seleccionar_fila(self, _event: object) -> None:
        seleccion = self._tabla.selection()
        if not seleccion:
            return
        id_usuario = seleccion[0]
        usuario = self._servidor.dao.obtener_por_id(id_usuario)
        if not usuario:
            return

        self._usuario_seleccionado = usuario.id
        self._entry_id.configure(state="normal")
        self._entry_id.delete(0, "end")
        self._entry_id.insert(0, usuario.id)

        self._entry_nombre.delete(0, "end")
        self._entry_nombre.insert(0, usuario.nombre)

        self._entry_telefono.delete(0, "end")
        self._entry_telefono.insert(0, usuario.telefono)

        self._entry_saldo.delete(0, "end")
        self._entry_saldo.insert(0, f"{usuario.saldo:.2f}")

        self._entry_password.delete(0, "end")
        self._var_admin.set(usuario.es_admin)

        self._lbl_objetivo_saldo.configure(
            text=f"{usuario.nombre} ({usuario.id})  |  Saldo: ${usuario.saldo:.2f}"
        )

    def _limpiar_formulario(self) -> None:
        self._usuario_seleccionado = None
        for entry in (
            self._entry_id,
            self._entry_nombre,
            self._entry_telefono,
            self._entry_saldo,
            self._entry_password,
            self._entry_monto,
        ):
            entry.delete(0, "end")
        self._var_admin.set(False)
        self._lbl_objetivo_saldo.configure(text="Seleccione un usuario en la tabla")
        self._tabla.selection_remove(self._tabla.selection())

    def _registrar(self) -> None:
        id_usuario = self._entry_id.get().strip()
        nombre = self._entry_nombre.get().strip()
        telefono = self._entry_telefono.get().strip()
        password = self._entry_password.get().strip()
        saldo_txt = self._entry_saldo.get().strip() or "0"

        if not id_usuario or not nombre or not password:
            messagebox.showwarning(
                "Campos requeridos",
                "Debe completar ID, nombre y contraseña para registrar un usuario.",
            )
            return

        try:
            saldo = cents(saldo_txt) / 100
            if saldo < 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Saldo inválido", "Usa un saldo no negativo con hasta dos decimales.")
            return

        usuario = Usuario(
            id=id_usuario,
            nombre=nombre,
            telefono=telefono,
            saldo=saldo,
            es_admin=self._var_admin.get(),
        )
        if not self._servidor.dao.registrar_usuario(usuario, password):
            messagebox.showerror("Error", f"No se pudo registrar '{id_usuario}'. ¿El ID ya existe?")
            return

        self._on_log(f"Usuario registrado: {id_usuario} ({nombre})")
        self._limpiar_formulario()
        self.refrescar_tabla()

    def _actualizar(self) -> None:
        id_usuario = self._entry_id.get().strip()
        nombre = self._entry_nombre.get().strip()
        telefono = self._entry_telefono.get().strip()
        password = self._entry_password.get().strip()
        saldo_txt = self._entry_saldo.get().strip() or "0"

        if not id_usuario or not nombre:
            messagebox.showwarning("Campos requeridos", "Indique ID y nombre del usuario.")
            return

        try:
            saldo = cents(saldo_txt) / 100
            if saldo < 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Saldo inválido", "Usa un saldo no negativo con hasta dos decimales.")
            return

        usuario = Usuario(
            id=id_usuario,
            nombre=nombre,
            telefono=telefono,
            saldo=saldo,
            es_admin=self._var_admin.get(),
        )
        if not self._servidor.dao.actualizar_usuario(usuario):
            messagebox.showerror("Error", f"No se encontró el usuario '{id_usuario}'.")
            return

        if password:
            self._servidor.dao.actualizar_password(id_usuario, password)

        self._servidor.notificar_saldo_usuario(id_usuario, saldo)
        self._on_log(f"Usuario actualizado: {id_usuario} (Saldo: ${saldo:.2f})")
        self.refrescar_tabla()
        self._al_seleccionar_fila(None)

    def _eliminar(self) -> None:
        id_usuario = self._entry_id.get().strip()
        if not id_usuario:
            messagebox.showwarning("Selección requerida", "Seleccione un usuario para eliminar.")
            return

        usuario_obj = self._servidor.dao.obtener_por_id(id_usuario)
        if usuario_obj is not None and usuario_obj.es_admin:
            total_admins = sum(1 for u in self._servidor.dao.listar_usuarios() if u.es_admin)
            if total_admins <= 1:
                messagebox.showwarning(
                    "Acción bloqueada",
                    "No se puede eliminar el último administrador del sistema.",
                )
                return

        if self._servidor.contar_cartones_usuario(id_usuario):
            messagebox.showwarning("Cartones activos", "Espera al cierre de la ronda para eliminar al jugador.")
            return

        if not messagebox.askyesno(
            "Confirmar eliminación",
            f"¿Desea eliminar permanentemente al usuario '{id_usuario}'?",
        ):
            return

        if not self._servidor.delete_player(id_usuario):
            messagebox.showerror("Error", f"No se pudo eliminar '{id_usuario}'.")
            return

        self._on_log(f"Usuario eliminado: {id_usuario}")
        self._limpiar_formulario()
        self.refrescar_tabla()

    def _ajustar_saldo(self, signo: float) -> None:
        id_usuario = self._usuario_seleccionado or self._entry_id.get().strip()
        if not id_usuario:
            messagebox.showwarning("Usuario requerido", "Seleccione un usuario en la tabla.")
            return

        try:
            monto = cents(self._entry_monto.get().strip()) / 100
            if monto <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Monto inválido", "Usa un monto positivo con hasta dos decimales.")
            return

        delta = monto * signo
        if not self._servidor.dao.ajustar_saldo(id_usuario, delta):
            messagebox.showerror(
                "Operación rechazada",
                "Saldo insuficiente o usuario inexistente.",
            )
            return

        actualizado = self._servidor.dao.obtener_por_id(id_usuario)
        if actualizado:
            notificado = self._servidor.notificar_saldo_usuario(id_usuario, actualizado.saldo)
            accion = "Abono" if delta > 0 else "Cobro"
            sufijo = " (sincronizado en vivo)" if notificado else ""
            self._on_log(
                f"{accion} de ${monto:.2f} a {id_usuario}. Nuevo saldo: ${actualizado.saldo:.2f}{sufijo}"
            )
            self._entry_monto.delete(0, "end")
            self.refrescar_tabla()
            self._al_seleccionar_fila(None)
