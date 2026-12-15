"""Validador de cartones ganadores en el servidor."""

from typing import Set

from comun_py.modelo import Carton, TipoJuego
from comun_py.validador import ValidadorCarton


class ValidadorBingo:
    """Comprueba si un cartón ganó según el historial oficial de bolitas y la modalidad activa."""

    TAMANO = 5

    @classmethod
    def es_ganador(cls, carton: Carton, bolitas_cantadas: Set[int], modalidad: TipoJuego) -> bool:
        """Verifica si el cartón cumple con la condición de victoria."""
        return ValidadorCarton.es_ganador(carton, bolitas_cantadas, modalidad)
