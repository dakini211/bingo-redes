"""Gestor del estado de la partida de Bingo en el servidor."""

import random
import threading
from typing import Dict, List, Optional, Set

from comun_py.modelo import Carton, TipoJuego


class GestorPartida:
    """Administra biombo de 75 bolitas, historial, modalidad activa y cartones vendidos."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._biombo: List[int] = []
        self._historial_ordenado: List[int] = []
        self._historial_conjunto: Set[int] = set()
        self._cartones_vendidos: Dict[str, Carton] = {}
        self._modalidad_activa: TipoJuego = TipoJuego.CARTON_LLENO
        self._partida_en_curso: bool = False

    def iniciar_partida(self, modalidad: TipoJuego) -> None:
        """Reinicia el biombo con 75 bolitas barajadas, limpia el historial y fija la modalidad."""
        with self._lock:
            self._biombo = list(range(1, 76))
            random.shuffle(self._biombo)
            self._historial_ordenado.clear()
            self._historial_conjunto.clear()
            self._modalidad_activa = modalidad
            self._partida_en_curso = True

    def sacar_siguiente_bolita(self) -> int:
        """Extrae la siguiente bolita sin repetición y la registra; devuelve -1 si no hay."""
        with self._lock:
            if not self._partida_en_curso or not self._biombo:
                return -1
            bolita = self._biombo.pop(0)
            self._historial_ordenado.append(bolita)
            self._historial_conjunto.add(bolita)
            return bolita

    def registrar_carton(self, carton: Carton) -> None:
        """Registra un cartón vendido para poder validarlo por su serial."""
        if carton and carton.serial:
            with self._lock:
                self._cartones_vendidos[carton.serial] = carton

    def obtener_carton_por_serial(self, serial: str) -> Optional[Carton]:
        """Busca un cartón vendido por su serial único."""
        with self._lock:
            return self._cartones_vendidos.get(serial)

    def finalizar_partida(self) -> None:
        """Finaliza la partida actual."""
        with self._lock:
            self._partida_en_curso = False

    def limpiar_cartones(self) -> None:
        """Limpia los cartones vendidos."""
        with self._lock:
            self._cartones_vendidos.clear()

    def get_historial_bolitas(self) -> Set[int]:
        with self._lock:
            return set(self._historial_conjunto)

    def get_historial_ordenado(self) -> List[int]:
        with self._lock:
            return list(self._historial_ordenado)

    def get_modalidad_activa(self) -> TipoJuego:
        with self._lock:
            return self._modalidad_activa

    def set_modalidad_activa(self, modalidad: TipoJuego) -> None:
        """Actualiza la modalidad activa sin alterar cartones ni historial."""
        if modalidad is not None:
            with self._lock:
                self._modalidad_activa = modalidad

    def is_partida_en_curso(self) -> bool:
        with self._lock:
            return self._partida_en_curso

    def get_bolitas_restantes(self) -> int:
        with self._lock:
            return len(self._biombo)
