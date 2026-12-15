"""Colores, fuentes y widgets de dibujo de la interfaz del servidor."""

import socket
import tkinter as tk
from typing import Optional

import customtkinter as ctk

from comun_py.modelo import TipoJuego
from comun_py.validador import ValidadorCarton

# Colores de fondo y bordes
BG_ROOT = "#0B0E14"
BG_PANEL = "#131822"
BG_CARD = "#1A2232"
BG_INPUT = "#111723"
BG_GHOST = "#161D2B"
BG_HOVER = "#232E44"

BORDER_SUBTLE = "#1E293B"
BORDER_CARD = "#263248"
BORDER_STRONG = "#2E3A50"

TEXT_PRIMARY = "#F8FAFC"
TEXT_SECONDARY = "#F1F5F9"
TEXT_MUTED = "#94A3B8"
TEXT_DIM = "#64748B"

# Colores de acento
ACCENT_CYAN = "#00D4FF"
ACCENT_BLUE = "#3B82F6"
ACCENT_EMERALD = "#10B981"
ACCENT_GOLD = "#FBBF24"
ACCENT_AMBER = "#F59E0B"
ACCENT_ROSE = "#F43F5E"
ACCENT_RED = "#EF4444"
ACCENT_VIOLET = "#8B5CF6"

COLORES_BINGO = {
    "B": "#3B82F6",
    "I": "#F43F5E",
    "N": "#10B981",
    "G": "#F59E0B",
    "O": "#8B5CF6",
}

FONT_FAMILY = "Segoe UI"
FONT_MONO = "Consolas"


def configurar_tema() -> None:
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")


def fuente(tamano: int, negrita: bool = False, mono: bool = False) -> ctk.CTkFont:
    return ctk.CTkFont(
        family=FONT_MONO if mono else FONT_FAMILY,
        size=tamano,
        weight="bold" if negrita else "normal",
    )


def color_bolita(numero: int) -> str:
    letra = ValidadorCarton.obtener_letra_bolita(numero)
    return COLORES_BINGO.get(letra, TEXT_DIM)


def obtener_ips_lan() -> list[str]:
    """Devuelve todas las direcciones IPv4 locales no-loopback (priorizando redes privadas LAN)."""
    ips: list[str] = []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            ip_defecto = s.getsockname()[0]
            if ip_defecto and not ip_defecto.startswith("127."):
                ips.append(ip_defecto)
    except OSError:
        pass

    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ip and not ip.startswith("127.") and ip not in ips:
                ips.append(ip)
    except OSError:
        pass

    if not ips:
        return ["127.0.0.1"]

    # Priorizar IPs privadas típicas de LAN/switch (192.168.x, 10.x, 172.16-31.x) sobre 169.254.x
    def prioridad(ip: str) -> tuple[int, str]:
        if ip.startswith("192.168."):
            return (0, ip)
        if ip.startswith("10."):
            return (1, ip)
        if ip.startswith("172."):
            return (2, ip)
        if ip.startswith("169.254."):
            return (4, ip)
        return (3, ip)

    return sorted(ips, key=prioridad)


def obtener_ip_lan() -> str:
    return obtener_ips_lan()[0]


class BolitaCanvas(tk.Canvas):
    def __init__(
        self,
        master: tk.Misc,
        tamano: int = 120,
        bg: str = BG_CARD,
        resaltado: bool = False,
    ) -> None:
        super().__init__(
            master,
            width=tamano,
            height=tamano,
            bg=bg,
            highlightthickness=0,
            bd=0,
        )
        self._tamano = tamano
        self._resaltado = resaltado
        self._numero: Optional[int] = None
        self.actualizar(None)

    def actualizar(self, numero: Optional[int], resaltado: Optional[bool] = None) -> None:
        self._numero = numero
        if resaltado is not None:
            self._resaltado = resaltado

        self.delete("all")
        s = self._tamano
        pad = max(4, s // 16)

        if numero is None or numero <= 0:
            self.create_oval(
                pad,
                pad,
                s - pad,
                s - pad,
                fill=BG_INPUT,
                outline=BORDER_CARD,
                width=2,
            )
            self.create_text(
                s / 2,
                s / 2,
                text="--",
                fill=TEXT_DIM,
                font=(FONT_FAMILY, max(11, s // 4), "bold"),
            )
            return

        letra = ValidadorCarton.obtener_letra_bolita(numero)
        color = COLORES_BINGO.get(letra, ACCENT_BLUE)

        if self._resaltado:
            self.create_oval(
                2,
                2,
                s - 2,
                s - 2,
                fill="",
                outline=ACCENT_CYAN,
                width=max(2, s // 34),
            )

        # Aro exterior
        self.create_oval(
            pad,
            pad,
            s - pad,
            s - pad,
            fill=color,
            outline=ACCENT_CYAN if self._resaltado else color,
            width=2 if self._resaltado else 1,
        )

        # Centro oscuro
        inner = max(pad + 5, int(s * 0.16))
        self.create_oval(
            inner,
            inner,
            s - inner,
            s - inner,
            fill=BG_ROOT,
            outline="",
        )

        if s >= 70:
            self.create_text(
                s / 2,
                s * 0.34,
                text=letra,
                fill=color,
                font=(FONT_FAMILY, max(10, s // 7), "bold"),
            )
            self.create_text(
                s / 2,
                s * 0.62,
                text=str(numero),
                fill=TEXT_PRIMARY,
                font=(FONT_FAMILY, max(16, int(s * 0.28)), "bold"),
            )
        else:
            self.create_text(
                s / 2,
                s * 0.33,
                text=letra,
                fill=color,
                font=(FONT_FAMILY, max(7, s // 5), "bold"),
            )
            self.create_text(
                s / 2,
                s * 0.66,
                text=str(numero),
                fill=TEXT_PRIMARY,
                font=(FONT_FAMILY, max(9, int(s * 0.26)), "bold"),
            )


class VistaPatronModalidad(tk.Canvas):
    def __init__(
        self,
        master: tk.Misc,
        tamano: int = 58,
        bg: str = BG_CARD,
        modalidad: TipoJuego = TipoJuego.CARTON_LLENO,
    ) -> None:
        super().__init__(
            master,
            width=tamano,
            height=tamano,
            bg=bg,
            highlightthickness=0,
            bd=0,
        )
        self._tamano = tamano
        self.actualizar(modalidad)

    def actualizar(self, modalidad: TipoJuego) -> None:
        self.delete("all")
        celdas = self._celdas_activas(modalidad)
        margen = 3
        espacio = 2
        celda = (self._tamano - 2 * margen - 4 * espacio) / 5.0

        for f in range(5):
            for c in range(5):
                x0 = margen + c * (celda + espacio)
                y0 = margen + f * (celda + espacio)
                x1 = x0 + celda
                y1 = y0 + celda

                es_centro = f == 2 and c == 2
                activa = (f, c) in celdas

                if es_centro:
                    fill = ACCENT_GOLD if activa else BORDER_STRONG
                elif activa:
                    fill = ACCENT_CYAN
                else:
                    fill = BG_INPUT

                self.create_rectangle(
                    x0,
                    y0,
                    x1,
                    y1,
                    fill=fill,
                    outline=BORDER_SUBTLE,
                    width=1,
                )

    @staticmethod
    def _celdas_activas(modalidad: TipoJuego) -> set[tuple[int, int]]:
        if modalidad == TipoJuego.LINEA_HORIZONTAL:
            return {(2, c) for c in range(5)}
        if modalidad == TipoJuego.LINEA_VERTICAL:
            return {(f, 2) for f in range(5)}
        if modalidad == TipoJuego.DIAGONAL:
            return {(i, i) for i in range(5)}
        if modalidad == TipoJuego.CUATRO_ESQUINAS:
            return {(0, 0), (0, 4), (4, 0), (4, 4)}
        return {(f, c) for f in range(5) for c in range(5)}
