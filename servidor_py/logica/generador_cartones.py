"""Generador de cartones válidos de Bingo 5x5."""

import random
import uuid

from servidor_py.modelos import Carton


class GeneradorCartones:
    """Genera matrices 5x5 válidas (rangos B-I-N-G-O sin repetidos) con serial único."""

    TAMANO = 5
    CENTRO = 2

    @classmethod
    def generar_carton(cls) -> Carton:
        """Genera un nuevo cartón de Bingo 5x5 con serial único."""
        numeros = [[0 for _ in range(cls.TAMANO)] for _ in range(cls.TAMANO)]

        for col in range(cls.TAMANO):
            inicio = col * 15 + 1
            fin = inicio + 14
            seleccion = random.sample(range(inicio, fin + 1), cls.TAMANO)

            for fila in range(cls.TAMANO):
                if col == cls.CENTRO and fila == cls.CENTRO:
                    numeros[fila][col] = 0  # Espacio libre central
                else:
                    numeros[fila][col] = seleccion[fila]

        serial = uuid.uuid4().hex[:8].upper()
        return Carton(serial=serial, numeros=numeros)
