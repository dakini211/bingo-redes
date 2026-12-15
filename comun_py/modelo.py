"""Modelos compartidos entre cliente y servidor."""

from dataclasses import dataclass, field
from enum import Enum
from typing import List


class TipoJuego(Enum):
    """Modalidades de victoria soportadas en una partida."""

    LINEA_HORIZONTAL = "Línea Horizontal (cualquier fila)"
    LINEA_VERTICAL = "Línea Vertical (cualquier columna)"
    DIAGONAL = "Diagonal"
    CUATRO_ESQUINAS = "Cuatro Esquinas"
    CARTON_LLENO = "Cartón Lleno"


@dataclass
class Usuario:
    """Representa a un usuario registrado en el sistema."""

    id: str
    nombre: str
    telefono: str = ""
    saldo: float = 0.0
    es_admin: bool = False

    @classmethod
    def desde_dict(cls, datos: dict) -> "Usuario":
        """Construye un Usuario a partir de un diccionario deserializado."""
        return cls(
            id=str(datos["id"]),
            nombre=str(datos.get("nombre", "")),
            telefono=str(datos.get("telefono", "")),
            saldo=float(datos.get("saldo", 0.0)),
            es_admin=bool(datos.get("es_admin", False)),
        )


@dataclass
class Carton:
    """Representa un cartón de Bingo 5x5 con su serial único."""

    serial: str
    numeros: List[List[int]]
    marcados: List[List[bool]] = field(init=False)

    def __post_init__(self) -> None:
        self.marcados = [[False for _ in range(5)] for _ in range(5)]
        self.marcados[2][2] = True  # El centro siempre inicia marcado

    @classmethod
    def desde_dict(cls, datos: dict) -> "Carton":
        """Construye un Carton a partir de un diccionario deserializado."""
        numeros = [[int(v) for v in fila] for fila in datos["numeros"]]
        carton = cls(serial=str(datos["serial"]), numeros=numeros)
        marcados = datos.get("marcados")
        if marcados and len(marcados) == 5:
            carton.marcados = [[bool(v) for v in fila] for fila in marcados]
            carton.marcados[2][2] = True
        return carton
