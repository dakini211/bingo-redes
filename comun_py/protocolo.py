"""Protocolo de mensajes JSON entre cliente y servidor."""

import dataclasses
import json
from enum import Enum
from typing import Any, Optional


class TipoMensaje(Enum):
    """Tipos de mensaje del protocolo de Bingo LAN."""

    LOGIN = "LOGIN"
    LOGIN_OK = "LOGIN_OK"
    LOGIN_ERROR = "LOGIN_ERROR"
    COMPRAR_CARTONES = "COMPRAR_CARTONES"
    CARTONES_ASIGNADOS = "CARTONES_ASIGNADOS"
    INICIO_JUEGO = "INICIO_JUEGO"
    BOLITA = "BOLITA"
    CANTAR_BINGO = "CANTAR_BINGO"
    GANADOR = "GANADOR"
    BINGO_INVALIDO = "BINGO_INVALIDO"
    NUEVA_RONDA = "NUEVA_RONDA"
    CONFIG_PARTIDA = "CONFIG_PARTIDA"
    ACTUALIZAR_SALDO = "ACTUALIZAR_SALDO"
    ERROR = "ERROR"


class _EncoderBingo(json.JSONEncoder):
    def default(self, obj: Any) -> Any:
        if dataclasses.is_dataclass(obj):
            return dataclasses.asdict(obj)
        if isinstance(obj, Enum):
            return obj.name
        return super().default(obj)


class Mensaje:
    """Contenedor de mensajes serializables a JSON."""

    def __init__(self, tipo: TipoMensaje, payload: Optional[str] = None) -> None:
        self.tipo = tipo
        self.payload = payload

    @classmethod
    def crear(cls, tipo: TipoMensaje, datos: Any = None) -> "Mensaje":
        payload = None if datos is None else json.dumps(datos, cls=_EncoderBingo)
        return cls(tipo=tipo, payload=payload)

    def a_json(self) -> str:
        return json.dumps({"tipo": self.tipo.value, "payload": self.payload})

    @classmethod
    def desde_json(cls, texto_json: str) -> "Mensaje":
        data = json.loads(texto_json)
        return cls(tipo=TipoMensaje(data["tipo"]), payload=data.get("payload"))

    def obtener_datos(self) -> Any:
        if self.payload is None:
            return None
        return json.loads(self.payload)
