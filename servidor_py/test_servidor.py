"""Pruebas unitarias para los módulos de BD y lógica del servidor en Python."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from servidor_py.bd.conexion_sqlite import ConexionSQLite, ruta_bd
from servidor_py.bd.usuario_dao import UsuarioDAO
from servidor_py.logica.generador_cartones import GeneradorCartones
from servidor_py.logica.gestor_partida import GestorPartida
from servidor_py.logica.validador_bingo import ValidadorBingo
from comun_py.modelo import TipoJuego, Usuario


class TestServidorBingo(unittest.TestCase):
    """Suite de pruebas para BD, generador de cartones, gestor de partida y validador."""

    def setUp(self) -> None:
        self._tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self._tmp_db.close()
        ConexionSQLite.cerrar_conexion()
        ConexionSQLite.URL_BD = self._tmp_db.name
        ConexionSQLite.inicializar_bd()
        self.dao = UsuarioDAO()

    def tearDown(self) -> None:
        ConexionSQLite.cerrar_conexion()
        if os.path.exists(self._tmp_db.name):
            os.remove(self._tmp_db.name)

    def test_ejecutable_usa_su_carpeta_para_la_base_de_datos(self) -> None:
        with tempfile.TemporaryDirectory() as carpeta:
            exe = Path(carpeta) / "BingoServidor.exe"
            with patch.object(sys, "frozen", True, create=True), patch.object(sys, "executable", str(exe)):
                self.assertEqual(Path(ruta_bd()), exe.with_name("bingo.db"))
            with patch.object(sys, "frozen", False, create=True):
                self.assertEqual(ruta_bd(), "bingo.db")

    def test_usuario_dao_registro_login_cobro_y_premio(self) -> None:
        u = Usuario(id="user1", nombre="Ana", telefono="04141234567", saldo=50.0, es_admin=False)
        self.assertTrue(self.dao.registrar_usuario(u, "secreto123"))
        self.assertFalse(self.dao.registrar_usuario(u, "otra"))  # ID duplicado

        self.assertIsNone(self.dao.validar_login("user1", "incorrecta"))
        logueado = self.dao.validar_login("user1", "secreto123")
        self.assertIsNotNone(logueado)
        self.assertEqual(logueado.nombre, "Ana")

        # Cobro válido e inválido
        self.assertTrue(self.dao.cobrar_cartones("user1", 20.0))
        self.assertFalse(self.dao.cobrar_cartones("user1", 100.0))  # Saldo insuficiente
        self.assertAlmostEqual(self.dao.obtener_por_id("user1").saldo, 30.0)

        # Acreditación de premio
        self.assertTrue(self.dao.acreditar_premio("user1", 75.0))
        self.assertAlmostEqual(self.dao.obtener_por_id("user1").saldo, 105.0)

    def test_generador_cartones_valido(self) -> None:
        carton = GeneradorCartones.generar_carton()
        self.assertEqual(len(carton.serial), 8)
        self.assertEqual(carton.numeros[2][2], 0)

        vistos = set()
        for col in range(5):
            inicio = col * 15 + 1
            fin = inicio + 14
            for fila in range(5):
                val = carton.numeros[fila][col]
                if fila == 2 and col == 2:
                    continue
                self.assertGreaterEqual(val, inicio)
                self.assertLessEqual(val, fin)
                self.assertNotIn(val, vistos)
                vistos.add(val)

    def test_gestor_partida_biombo_y_serial(self) -> None:
        gestor = GestorPartida()
        gestor.iniciar_partida(TipoJuego.LINEA_HORIZONTAL)

        bolitas = [gestor.sacar_siguiente_bolita() for _ in range(75)]
        self.assertEqual(len(set(bolitas)), 75)
        self.assertEqual(gestor.sacar_siguiente_bolita(), -1)

        carton = GeneradorCartones.generar_carton()
        gestor.registrar_carton(carton)
        self.assertEqual(gestor.obtener_carton_por_serial(carton.serial), carton)

    def test_validador_bingo_linea_y_carton_lleno(self) -> None:
        carton = GeneradorCartones.generar_carton()
        self.assertFalse(ValidadorBingo.es_ganador(carton, set(), TipoJuego.LINEA_HORIZONTAL))

        # Completar primera fila
        fila_0 = {carton.numeros[0][c] for c in range(5)}
        self.assertTrue(ValidadorBingo.es_ganador(carton, fila_0, TipoJuego.LINEA_HORIZONTAL))
        self.assertFalse(ValidadorBingo.es_ganador(carton, fila_0, TipoJuego.CARTON_LLENO))

        # Completar todo el cartón
        todas = {carton.numeros[f][c] for f in range(5) for c in range(5) if carton.numeros[f][c] != 0}
        self.assertTrue(ValidadorBingo.es_ganador(carton, todas, TipoJuego.CARTON_LLENO))


if __name__ == "__main__":
    unittest.main()
