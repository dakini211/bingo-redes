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
        # Con solo_marcados=True no cuenta como listo hasta marcar las casillas
        self.assertEqual(
            ValidadorCarton.faltantes_para_ganar(
                carton, esquinas_4, TipoJuego.CUATRO_ESQUINAS, solo_marcados=True
            ),
            4,
        )
        carton.marcados[0][0] = True
        carton.marcados[0][4] = True
        carton.marcados[4][0] = True
        carton.marcados[4][4] = True
        self.assertEqual(
            ValidadorCarton.faltantes_para_ganar(
                carton, esquinas_4, TipoJuego.CUATRO_ESQUINAS, solo_marcados=True
            ),
            0,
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

    def test_nueva_ronda_reconectar_y_bloqueo_admin_en_cliente(self) -> None:
        self.dao.registrar_usuario(Usuario(id="p2", nombre="Lucia", saldo=100.0), "pass123")
        servidor = ServidorTCP(host="127.0.0.1", puerto=0, precio_carton=10.0, premio_partida=50.0)
        servidor.inicializar_admin_por_defecto()
        servidor.iniciar()
        puerto = servidor._server_socket.getsockname()[1]

        # 1. Bloquear login de admin en el cliente
        ev_admin_err = threading.Event()
        cli_admin = ClienteTCP(
            on_mensaje=lambda m: ev_admin_err.set() if m.tipo == TipoMensaje.LOGIN_ERROR else None
        )
        cli_admin.conectar("127.0.0.1", puerto)
        try:
            cli_admin.enviar_login("admin", "admin123")
            self.assertTrue(ev_admin_err.wait(timeout=2.0))
        finally:
            cli_admin.desconectar()

        # 2. Compra cartón, desconecta, inicia partida y reconecta sincronizando estado
        ev_login1 = threading.Event()
        ev_cartones1 = threading.Event()
        cli1 = ClienteTCP(
            on_mensaje=lambda m: (
                ev_login1.set() if m.tipo == TipoMensaje.LOGIN_OK
                else (ev_cartones1.set() if m.tipo == TipoMensaje.CARTONES_ASIGNADOS else None)
            )
        )
        cli1.conectar("127.0.0.1", puerto)
        cli1.enviar_login("p2", "pass123")
        self.assertTrue(ev_login1.wait(timeout=2.0))
        cli1.comprar_cartones(2)
        self.assertTrue(ev_cartones1.wait(timeout=2.0))
        cli1.desconectar()

        # Esperar a que el servidor limpie la sesión anterior
        for _ in range(30):
            if not servidor.obtener_usuarios_conectados():
                break
            threading.Event().wait(0.05)
        servidor.iniciar_partida(TipoJuego.LINEA_HORIZONTAL)
        servidor.sacar_y_enviar_bolita()

        ev_resync_login = threading.Event()
        ev_resync_cartones = threading.Event()
        ev_resync_inicio = threading.Event()
        ev_resync_bolita = threading.Event()
        ev_nueva_ronda = threading.Event()
        errores_reconn = []

        def on_msg_reconn(m: Mensaje) -> None:
            if m.tipo == TipoMensaje.LOGIN_OK:
                ev_resync_login.set()
            elif m.tipo in (TipoMensaje.LOGIN_ERROR, TipoMensaje.ERROR):
                errores_reconn.append((m.tipo.value, m.obtener_datos()))
            elif m.tipo == TipoMensaje.CARTONES_ASIGNADOS:
                ev_resync_cartones.set()
            elif m.tipo == TipoMensaje.INICIO_JUEGO:
                ev_resync_inicio.set()
            elif m.tipo == TipoMensaje.BOLITA:
                ev_resync_bolita.set()
            elif m.tipo == TipoMensaje.NUEVA_RONDA:
                ev_nueva_ronda.set()

        cli2 = ClienteTCP(on_mensaje=on_msg_reconn)
        cli2.conectar("127.0.0.1", puerto)
        try:
            cli2.enviar_login("p2", "pass123")
            self.assertTrue(ev_resync_login.wait(timeout=2.0), f"Login falló: {errores_reconn}")
            self.assertTrue(ev_resync_cartones.wait(timeout=2.0), f"Sin cartones: {errores_reconn}")
            self.assertTrue(ev_resync_inicio.wait(timeout=2.0))
            self.assertTrue(ev_resync_bolita.wait(timeout=2.0))

            servidor.reiniciar_ronda()
            self.assertTrue(ev_nueva_ronda.wait(timeout=2.0))
        finally:
            cli2.desconectar()
            servidor.detener()

    def test_cambiar_modalidad_conserva_cartones_y_reconexion_inmediata(self) -> None:
        self.dao.registrar_usuario(Usuario(id="p3", nombre="Mario", saldo=100.0), "pass123")
        servidor = ServidorTCP(host="127.0.0.1", puerto=0, precio_carton=10.0, premio_partida=50.0)
        servidor.iniciar()
        puerto = servidor._server_socket.getsockname()[1]

        ev_login1 = threading.Event()
        ev_cartones1 = threading.Event()
        ev_config_mod = threading.Event()
        ev_desconectado1 = threading.Event()
        configs_recibidas = []

        def on_msg1(m: Mensaje) -> None:
            if m.tipo == TipoMensaje.LOGIN_OK:
                ev_login1.set()
            elif m.tipo == TipoMensaje.CARTONES_ASIGNADOS:
                ev_cartones1.set()
            elif m.tipo == TipoMensaje.CONFIG_PARTIDA:
                datos = m.obtener_datos() or {}
                configs_recibidas.append(datos)
                if datos.get("modalidad") == TipoJuego.CUATRO_ESQUINAS.name:
                    ev_config_mod.set()

        cli1 = ClienteTCP(
            on_mensaje=on_msg1,
            on_desconexion=lambda _mot: ev_desconectado1.set(),
        )
        cli1.conectar("127.0.0.1", puerto)
        cli2 = None
        try:
            cli1.enviar_login("p3", "pass123")
            self.assertTrue(ev_login1.wait(timeout=2.0))
            cli1.comprar_cartones(2)
            self.assertTrue(ev_cartones1.wait(timeout=2.0))
            self.assertEqual(servidor.contar_cartones_usuario("p3"), 2)

            # Players keep their cards when selecting the pattern before the game.
            servidor.cambiar_modalidad(TipoJuego.CUATRO_ESQUINAS)
            self.assertTrue(ev_config_mod.wait(timeout=2.0))
            self.assertEqual(servidor.contar_cartones_usuario("p3"), 2)

            servidor.iniciar_partida(TipoJuego.CUATRO_ESQUINAS)
            servidor.cambiar_modalidad(TipoJuego.DIAGONAL)
            self.assertEqual(servidor.gestor.get_modalidad_activa(), TipoJuego.CUATRO_ESQUINAS)
            self.assertEqual(servidor.contar_cartones_usuario("p3"), 2)

            # Reiniciar ronda conservando cartones mantiene los 2 cartones
            servidor.reiniciar_ronda(conservar_cartones=True)
            self.assertEqual(servidor.contar_cartones_usuario("p3"), 2)

            # Reconexión inmediata del mismo jugador SIN esperar a que cierre la sesión anterior
            ev_login2 = threading.Event()
            ev_cartones2 = threading.Event()
            cartones_reconn = []

            def on_msg2(m: Mensaje) -> None:
                if m.tipo == TipoMensaje.LOGIN_OK:
                    ev_login2.set()
                elif m.tipo == TipoMensaje.CARTONES_ASIGNADOS:
                    cartones_reconn.extend(m.obtener_datos() or [])
                    ev_cartones2.set()

            cli2 = ClienteTCP(on_mensaje=on_msg2)
            cli2.conectar("127.0.0.1", puerto)
            cli2.enviar_login("p3", "pass123")
            self.assertTrue(ev_login2.wait(timeout=2.0))
            self.assertTrue(ev_cartones2.wait(timeout=2.0))
            self.assertEqual(len(cartones_reconn), 2)
            self.assertTrue(ev_desconectado1.wait(timeout=2.0))

            # La nueva sesión sigue activa incluso después de que la vieja se desconectó
            conectados = [u.id for u in servidor.obtener_usuarios_conectados()]
            self.assertEqual(conectados, ["p3"])
        finally:
            cli1.desconectar()
            if cli2 is not None:
                cli2.desconectar()
            servidor.detener()


if __name__ == "__main__":
    unittest.main()
