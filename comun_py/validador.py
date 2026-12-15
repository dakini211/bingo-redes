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
        solo_marcados: bool = False,
    ) -> int:
        """Calcula la cantidad mínima de casillas pendientes para completar la modalidad."""
        if carton is None or not carton.numeros or bolitas_cantadas is None or modalidad is None:
            return 25

        numeros = carton.numeros
        marcados = carton.marcados

        def ok(f: int, c: int) -> bool:
            num = numeros[f][c]
            if num == 0:
                return True
            if num not in bolitas_cantadas:
                return False
            return bool(marcados[f][c]) if solo_marcados else True

        def faltantes_coords(coords: List[tuple[int, int]]) -> int:
            return sum(1 for f, c in coords if not ok(f, c))

        if modalidad == TipoJuego.LINEA_HORIZONTAL:
            return min(
                faltantes_coords([(f, c) for c in range(cls.TAMANO)])
                for f in range(cls.TAMANO)
            )

        if modalidad == TipoJuego.LINEA_VERTICAL:
            return min(
                faltantes_coords([(f, c) for f in range(cls.TAMANO)])
                for c in range(cls.TAMANO)
            )

        if modalidad == TipoJuego.DIAGONAL:
            principal = [(i, i) for i in range(cls.TAMANO)]
            secundaria = [(i, cls.TAMANO - 1 - i) for i in range(cls.TAMANO)]
            return min(faltantes_coords(principal), faltantes_coords(secundaria))

        if modalidad == TipoJuego.CUATRO_ESQUINAS:
            esquinas = [
                (0, 0),
                (0, cls.TAMANO - 1),
                (cls.TAMANO - 1, 0),
                (cls.TAMANO - 1, cls.TAMANO - 1),
            ]
            return faltantes_coords(esquinas)

        if modalidad == TipoJuego.CARTON_LLENO:
            todas = [(f, c) for f in range(cls.TAMANO) for c in range(cls.TAMANO)]
            return faltantes_coords(todas)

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
