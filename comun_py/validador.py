"""Validador compartido de cartones y utilidades de bolitas de Bingo."""

from typing import List, Optional, Set

from comun_py.modelo import Carton, TipoJuego


class ValidadorCarton:
    """Evalúa condiciones de victoria, faltantes y formato de bolitas (B-I-N-G-O)."""

    TAMANO = 5

    @classmethod
    def es_ganador(
        cls,
        carton: Optional[Carton],
        bolitas_cantadas: Optional[Set[int]],
        modalidad: Optional[TipoJuego],
    ) -> bool:
        """Verifica si el cartón cumple con la condición de victoria."""
        if carton is None or not carton.numeros or bolitas_cantadas is None or modalidad is None:
            return False
        return cls.faltantes_para_ganar(carton, bolitas_cantadas, modalidad) == 0

    @classmethod
    def faltantes_para_ganar(
        cls,
        carton: Optional[Carton],
        bolitas_cantadas: Optional[Set[int]],
        modalidad: Optional[TipoJuego],
    ) -> int:
        """Calcula la cantidad mínima de casillas pendientes para completar la modalidad."""
        if carton is None or not carton.numeros or bolitas_cantadas is None or modalidad is None:
            return 25

        numeros = carton.numeros

        if modalidad == TipoJuego.LINEA_HORIZONTAL:
            return min(
                cls._contar_faltantes_grupo([numeros[f][c] for c in range(cls.TAMANO)], bolitas_cantadas)
                for f in range(cls.TAMANO)
            )

        if modalidad == TipoJuego.LINEA_VERTICAL:
            return min(
                cls._contar_faltantes_grupo([numeros[f][c] for f in range(cls.TAMANO)], bolitas_cantadas)
                for c in range(cls.TAMANO)
            )

        if modalidad == TipoJuego.DIAGONAL:
            principal = [numeros[i][i] for i in range(cls.TAMANO)]
            secundaria = [numeros[i][cls.TAMANO - 1 - i] for i in range(cls.TAMANO)]
            return min(
                cls._contar_faltantes_grupo(principal, bolitas_cantadas),
                cls._contar_faltantes_grupo(secundaria, bolitas_cantadas),
            )

        if modalidad == TipoJuego.CUATRO_ESQUINAS:
            esquinas = [
                numeros[0][0],
                numeros[0][cls.TAMANO - 1],
                numeros[cls.TAMANO - 1][0],
                numeros[cls.TAMANO - 1][cls.TAMANO - 1],
            ]
            return cls._contar_faltantes_grupo(esquinas, bolitas_cantadas)

        if modalidad == TipoJuego.CARTON_LLENO:
            todas = [
                numeros[f][c]
                for f in range(cls.TAMANO)
                for c in range(cls.TAMANO)
            ]
            return cls._contar_faltantes_grupo(todas, bolitas_cantadas)

        return 25

    @staticmethod
    def obtener_letra_bolita(numero: int) -> str:
        """Devuelve la letra B-I-N-G-O correspondiente a una bolita del 1 al 75."""
        if 1 <= numero <= 15:
            return "B"
        if 16 <= numero <= 30:
            return "I"
        if 31 <= numero <= 45:
            return "N"
        if 46 <= numero <= 60:
            return "G"
        if 61 <= numero <= 75:
            return "O"
        return ""

    @classmethod
    def formatear_bolita(cls, numero: int) -> str:
        """Formatea una bolita como 'B-12' o '--' si está fuera de rango."""
        letra = cls.obtener_letra_bolita(numero)
        if not letra:
            return "--"
        return f"{letra}-{numero}"

    @staticmethod
    def _casilla_valida(numero: int, bolitas_cantadas: Set[int]) -> bool:
        return numero == 0 or numero in bolitas_cantadas

    @classmethod
    def _contar_faltantes_grupo(cls, grupo: List[int], bolitas_cantadas: Set[int]) -> int:
        return sum(1 for n in grupo if not cls._casilla_valida(n, bolitas_cantadas))
