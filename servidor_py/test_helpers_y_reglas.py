"""Pruebas unitarias e integración para utilidades compartidas, DAO extendido y reglas de ronda."""

import os
import tempfile
import threading
import unittest

from cliente_py.red.cliente_tcp import ClienteTCP
from comun_py.modelo import Carton, TipoJuego, Usuario
from comun_py.protocolo import Mensaje, TipoMensaje
from comun_py.validador import ValidadorCarton
from servidor_py.bd.conexion_sqlite import ConexionSQLite
from servidor_py.bd.usuario_dao import UsuarioDAO
from servidor_py.logica.generador_cartones import GeneradorCartones
from servidor_py.red.servidor_tcp import ServidorTCP


class TestHelpersYReglasBingo(unittest.TestCase):
    """Valida ValidadorCarton, deserialización, saldo atómico y límite acumulativo de cartones."""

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

    def test_validador_carton_faltantes_y_formato(self) -> None:
        self.assertEqual(ValidadorCarton.obtener_letra_bolita(1), "B")
        self.assertEqual(ValidadorCarton.obtener_letra_bolita(30), "I")
        self.assertEqual(ValidadorCarton.obtener_letra_bolita(31), "N")
        self.assertEqual(ValidadorCarton.obtener_letra_bolita(54), "G")
        self.assertEqual(ValidadorCarton.obtener_letra_bolita(75), "O")
        self.assertEqual(ValidadorCarton.formatear_bolita(54), "G-54")
        self.assertEqual(ValidadorCarton.formatear_bolita(0), "--")

        carton = GeneradorCartones.generar_carton()
        # Cuatro esquinas sin bolitas -> faltan 4
        self.assertEqual(
            ValidadorCarton.faltantes_para_ganar(carton, set(), TipoJuego.CUATRO_ESQUINAS),
            4,
        )
        esquinas_3 = {carton.numeros[0][0], carton.numeros[0][4], carton.numeros[4][0]}
        self.assertEqual(
            ValidadorCarton.faltantes_para_ganar(carton, esquinas_3, TipoJuego.CUATRO_ESQUINAS),
            1,
        )
        esquinas_4 = esquinas_3 | {carton.numeros[4][4]}
        self.assertTrue(
            ValidadorCarton.es_ganador(carton, esquinas_4, TipoJuego.CUATRO_ESQUINAS)
        )

    def test_desde_dict_usuario_y_carton(self) -> None:
        u = Usuario.desde_dict(
            {"id": "j1", "nombre": "Luis", "telefono": "0412", "saldo": 42.5, "es_admin": False}
        )
        self.assertEqual(u.id, "j1")
        self.assertAlmostEqual(u.saldo, 42.5)
        self.assertFalse(u.es_admin)

        orig = GeneradorCartones.generar_carton()
        orig.marcados[0][0] = True
        copia = Carton.desde_dict(
            {"serial": orig.serial, "numeros": orig.numeros, "marcados": orig.marcados}
        )
        self.assertEqual(copia.serial, orig.serial)
        self.assertTrue(copia.marcados[0][0])
        self.assertTrue(copia.marcados[2][2])

    def test_usuario_dao_ajustar_saldo_password_y_eliminar(self) -> None:
        u = Usuario(id="u_test", nombre="Maria", saldo=50.0, es_admin=False)
        self.assertTrue(self.dao.registrar_usuario(u, "clave1"))

        # Ajuste positivo y negativo atómico
        self.assertTrue(self.dao.ajustar_saldo("u_test", 25.0))
        self.assertAlmostEqual(self.dao.obtener_por_id("u_test").saldo, 75.0)
        self.assertFalse(self.dao.ajustar_saldo("u_test", -100.0))  # No permite saldo negativo
        self.assertAlmostEqual(self.dao.obtener_por_id("u_test").saldo, 75.0)
        self.assertTrue(self.dao.ajustar_saldo("u_test", -25.0))
        self.assertAlmostEqual(self.dao.obtener_por_id("u_test").saldo, 50.0)

        # Cambio de contraseña
        self.assertTrue(self.dao.actualizar_password("u_test", "clave2"))
        self.assertIsNone(self.dao.validar_login("u_test", "clave1"))
        self.assertIsNotNone(self.dao.validar_login("u_test", "clave2"))

        # Eliminación
        self.assertTrue(self.dao.eliminar_usuario("u_test"))
        self.assertIsNone(self.dao.obtener_por_id("u_test"))

    def test_limite_acumulativo_4_cartones_y_saldo_en_vivo(self) -> None:
        self.dao.registrar_usuario(Usuario(id="p1", nombre="Pedro", saldo=200.0), "pass123")
        servidor = ServidorTCP(host="127.0.0.1", puerto=0, precio_carton=10.0, premio_partida=50.0)
        servidor.inicializar_admin_por_defecto()
        self.assertIsNotNone(self.dao.validar_login("admin", "admin123"))

        servidor.iniciar()
        puerto = servidor._server_socket.getsockname()[1]

        ev_login = threading.Event()
        ev_cartones = threading.Event()
        ev_error = threading.Event()
        ev_saldo_vivo = threading.Event()
        saldos_recibidos = []
        errores_recibidos = []

        def on_msg(msg: Mensaje) -> None:
            if msg.tipo == TipoMensaje.LOGIN_OK:
                ev_login.set()
            elif msg.tipo == TipoMensaje.CARTONES_ASIGNADOS:
                ev_cartones.set()
            elif msg.tipo == TipoMensaje.ERROR:
                errores_recibidos.append((msg.obtener_datos() or {}).get("mensaje", ""))
                ev_error.set()
            elif msg.tipo == TipoMensaje.ACTUALIZAR_SALDO:
                saldos_recibidos.append(float((msg.obtener_datos() or {}).get("saldo", 0.0)))
                if len(saldos_recibidos) >= 2:
                    ev_saldo_vivo.set()

        cliente = ClienteTCP(on_mensaje=on_msg)
        cliente.conectar("127.0.0.1", puerto)
        try:
            cliente.enviar_login("p1", "pass123")
            self.assertTrue(ev_login.wait(timeout=2.0))

            # Compra inicial de 3 cartones
            cliente.comprar_cartones(3)
            self.assertTrue(ev_cartones.wait(timeout=2.0))
            self.assertEqual(servidor.contar_cartones_usuario("p1"), 3)

            # Intento de comprar 2 más (total 5 > 4) debe ser rechazado
            cliente.comprar_cartones(2)
            self.assertTrue(ev_error.wait(timeout=2.0))
            self.assertEqual(servidor.contar_cartones_usuario("p1"), 3)
            self.assertTrue(any("4 cartones" in e for e in errores_recibidos))

            # Notificación de saldo en vivo desde el admin
            self.assertTrue(self.dao.ajustar_saldo("p1", 50.0))
            nuevo_saldo = self.dao.obtener_por_id("p1").saldo
            self.assertTrue(servidor.notificar_saldo_usuario("p1", nuevo_saldo))
            self.assertTrue(ev_saldo_vivo.wait(timeout=2.0))
            self.assertAlmostEqual(saldos_recibidos[-1], nuevo_saldo)

            # Reiniciar ronda limpia cartones asignados
            servidor.reiniciar_ronda()
            self.assertEqual(servidor.contar_cartones_usuario("p1"), 0)
        finally:
            cliente.desconectar()
            servidor.detener()


if __name__ == "__main__":
    unittest.main()
