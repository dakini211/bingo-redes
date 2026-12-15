"""Prueba de integración TCP completa entre ServidorTCP y ClienteTCP."""

import os
import tempfile
import threading
import unittest

from cliente_py.red.cliente_tcp import ClienteTCP
from comun_py.modelo import TipoJuego, Usuario
from comun_py.protocolo import Mensaje, TipoMensaje
from servidor_py.bd.conexion_sqlite import ConexionSQLite
from servidor_py.bd.usuario_dao import UsuarioDAO
from servidor_py.red.servidor_tcp import ServidorTCP


class TestIntegracionTCP(unittest.TestCase):
    """Simula una partida completa por sockets TCP en red local."""

    def setUp(self) -> None:
        self._tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self._tmp_db.close()
        ConexionSQLite.cerrar_conexion()
        ConexionSQLite.URL_BD = self._tmp_db.name
        ConexionSQLite.inicializar_bd()

        dao = UsuarioDAO()
        dao.registrar_usuario(Usuario(id="jugador1", nombre="Carlos", saldo=100.0), "clave123")

        self.servidor = ServidorTCP(host="127.0.0.1", puerto=0, precio_carton=10.0, premio_partida=50.0)
        self.servidor.iniciar()
        self.puerto = self.servidor._server_socket.getsockname()[1]

    def tearDown(self) -> None:
        self.servidor.detener()
        ConexionSQLite.cerrar_conexion()
        if os.path.exists(self._tmp_db.name):
            os.remove(self._tmp_db.name)

    def test_flujo_completo_tcp(self) -> None:
        eventos = []
        evento_login = threading.Event()
        evento_cartones = threading.Event()
        evento_ganador = threading.Event()

        def on_mensaje(msg: Mensaje) -> None:
            eventos.append(msg)
            if msg.tipo == TipoMensaje.LOGIN_OK:
                evento_login.set()
            elif msg.tipo == TipoMensaje.CARTONES_ASIGNADOS:
                evento_cartones.set()
            elif msg.tipo == TipoMensaje.GANADOR:
                evento_ganador.set()

        cliente = ClienteTCP(on_mensaje=on_mensaje)
        cliente.conectar("127.0.0.1", self.puerto)

        try:
            self.assertTrue(cliente.enviar_login("jugador1", "clave123"))
            self.assertTrue(evento_login.wait(timeout=2.0))

            self.assertTrue(cliente.comprar_cartones(2))
            self.assertTrue(evento_cartones.wait(timeout=2.0))

            msg_cartones = next(m for m in eventos if m.tipo == TipoMensaje.CARTONES_ASIGNADOS)
            cartones = msg_cartones.obtener_datos()
            self.assertEqual(len(cartones), 2)
            serial = cartones[0]["serial"]

            # Iniciar partida en CARTON_LLENO y sacar las 75 bolitas para asegurar victoria
            self.servidor.iniciar_partida(TipoJuego.CARTON_LLENO)
            for _ in range(75):
                self.servidor.sacar_y_enviar_bolita()

            self.assertTrue(cliente.cantar_bingo(serial))
            self.assertTrue(evento_ganador.wait(timeout=2.0))

            msg_ganador = next(m for m in eventos if m.tipo == TipoMensaje.GANADOR)
            self.assertEqual(msg_ganador.obtener_datos()["serial"], serial)

            # Saldo inicial 100 - 20 (2 cartones) + 50 (premio) = 130
            saldo_final = UsuarioDAO().obtener_por_id("jugador1").saldo
            self.assertAlmostEqual(saldo_final, 130.0)
        finally:
            cliente.desconectar()


if __name__ == "__main__":
    unittest.main()
