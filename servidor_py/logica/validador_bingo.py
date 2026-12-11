"""Validador de cartones ganadores en el servidor."""

from typing import List, Set

from servidor_py.modelos import Carton, TipoJuego


class ValidadorBingo:
    """Comprueba si un cartón ganó según el historial oficial de bolitas y la modalidad activa."""

    TAMANO = 5

    @classmethod
    def es_ganador(cls, carton: Carton, bolitas_cantadas: Set[int], modalidad: TipoJuego) -> bool:
        """Verifica si el cartón cumple con la condición de victoria."""
        if carton is None or not carton.numeros or bolitas_cantadas is None or modalidad is None:
            return False

        numeros = carton.numeros

        if modalidad == TipoJuego.LINEA_HORIZONTAL:
            return cls._validar_linea_horizontal(numeros, bolitas_cantadas)
        if modalidad == TipoJuego.LINEA_VERTICAL:
            return cls._validar_linea_vertical(numeros, bolitas_cantadas)
        if modalidad == TipoJuego.DIAGONAL:
            return cls._validar_diagonal(numeros, bolitas_cantadas)
        if modalidad == TipoJuego.CUATRO_ESQUINAS:
            return cls._validar_cuatro_esquinas(numeros, bolitas_cantadas)
        if modalidad == TipoJuego.CARTON_LLENO:
            return cls._validar_carton_lleno(numeros, bolitas_cantadas)
        return False

    @staticmethod
    def _casilla_valida(numero: int, bolitas_cantadas: Set[int]) -> bool:
        return numero == 0 or numero in bolitas_cantadas

    @classmethod
    def _validar_linea_horizontal(cls, numeros: List[List[int]], bolitas: Set[int]) -> bool:
        return any(
            all(cls._casilla_valida(numeros[f][c], bolitas) for c in range(cls.TAMANO))
            for f in range(cls.TAMANO)
        )

    @classmethod
    def _validar_linea_vertical(cls, numeros: List[List[int]], bolitas: Set[int]) -> bool:
        return any(
            all(cls._casilla_valida(numeros[f][c], bolitas) for f in range(cls.TAMANO))
            for c in range(cls.TAMANO)
        )

    @classmethod
    def _validar_diagonal(cls, numeros: List[List[int]], bolitas: Set[int]) -> bool:
        principal = all(cls._casilla_valida(numeros[i][i], bolitas) for i in range(cls.TAMANO))
        secundaria = all(cls._casilla_valida(numeros[i][cls.TAMANO - 1 - i], bolitas) for i in range(cls.TAMANO))
        return principal or secundaria

    @classmethod
    def _validar_cuatro_esquinas(cls, numeros: List[List[int]], bolitas: Set[int]) -> bool:
        return (
            cls._casilla_valida(numeros[0][0], bolitas)
            and cls._casilla_valida(numeros[0][cls.TAMANO - 1], bolitas)
            and cls._casilla_valida(numeros[cls.TAMANO - 1][0], bolitas)
            and cls._casilla_valida(numeros[cls.TAMANO - 1][cls.TAMANO - 1], bolitas)
        )

    @classmethod
    def _validar_carton_lleno(cls, numeros: List[List[int]], bolitas: Set[int]) -> bool:
        return all(
            cls._casilla_valida(numeros[f][c], bolitas)
            for f in range(cls.TAMANO)
            for c in range(cls.TAMANO)
        )
