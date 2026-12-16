"""Round lifecycle tests using local sockets and a temporary SQLite database."""

import secrets
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import Queue
from threading import Barrier
from unittest.mock import patch

from cliente_py.red.cliente_tcp import ClienteTCP
from comun_py.modelo import TipoJuego, Usuario
from comun_py.protocolo import TipoMensaje
from servidor_py.bd.conexion_sqlite import ConexionSQLite
from servidor_py.bd.round_store import RoundStore
from servidor_py.bd.usuario_dao import UsuarioDAO
from servidor_py.money import cents
from servidor_py.red.servidor_tcp import ServidorTCP


class RoundTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        ConexionSQLite.cerrar_conexion()
        self.addCleanup(setattr, ConexionSQLite, "URL_BD", ConexionSQLite.URL_BD)
        self.addCleanup(ConexionSQLite.cerrar_conexion)
        ConexionSQLite.URL_BD = str(Path(folder.name) / "test.db")
        ConexionSQLite.inicializar_bd()
        self.dao = UsuarioDAO()
        self.password = secrets.token_hex(8)
        player = Usuario("test", "Ana", saldo=0.30)
        self.assertTrue(self.dao.registrar_usuario(player, self.password))
        self.connect()

    def connect(self):
        self.server = ServidorTCP("127.0.0.1", 0, precio_carton=0.10, premio_partida=1.20)
        self.server.iniciar()
        self.addCleanup(self.server.detener)
        self.messages = Queue()
        self.client = ClienteTCP(on_mensaje=self.messages.put)
        port = self.server._server_socket.getsockname()[1]
        self.client.conectar("127.0.0.1", port)
        self.addCleanup(self.client.desconectar)
        self.client.enviar_login("test", self.password)
        self.receive(TipoMensaje.LOGIN_OK)
        self.receive(TipoMensaje.CONFIG_PARTIDA)

    def restart(self):
        self.client.desconectar()
        self.server.detener()
        ConexionSQLite.cerrar_conexion()
        ConexionSQLite.inicializar_bd()
        self.connect()

    def receive(self, expected):
        message = self.messages.get(timeout=3)
        self.assertEqual(message.tipo, expected)
        return message.obtener_datos()

    def buy(self, count=1):
        self.client.comprar_cartones(count)
        cards = self.receive(TipoMensaje.CARTONES_ASIGNADOS)
        self.assertEqual(len(cards), count)
        self.receive(TipoMensaje.ACTUALIZAR_SALDO)
        return cards

    def start(self):
        self.server.iniciar_partida(TipoJuego.CARTON_LLENO)
        self.receive(TipoMensaje.INICIO_JUEGO)

    def draw(self, count):
        numbers = []
        for _ in range(count):
            number = self.server.sacar_y_enviar_bolita()
            self.assertEqual(self.receive(TipoMensaje.BOLITA)["numero"], number)
            numbers.append(number)
        return numbers

    def test_invalid_quantity_does_not_charge_player(self):
        for quantity in (0, 1.5, 5, True):
            self.client.comprar_cartones(quantity)
            self.receive(TipoMensaje.ERROR)
        self.assertEqual(self.dao.obtener_por_id("test").saldo, 0.30)
        self.assertEqual(self.server.total_cartones_vendidos(), 0)

    def test_exact_balance_and_invalid_amounts(self):
        self.buy(3)
        self.assertEqual(self.dao.obtener_por_id("test").saldo, 0)
        self.client.comprar_cartones(1)
        self.receive(TipoMensaje.ERROR)
        self.assertEqual(self.server.total_cartones_vendidos(), 3)
        for value in ("0.001", "NaN", "Infinity", "abc"):
            with self.assertRaises(ValueError):
                cents(value)

    def test_failed_card_save_rolls_back_debit(self):
        with patch.object(RoundStore, "save_cards", side_effect=sqlite3.IntegrityError):
            self.client.comprar_cartones(1)
            self.receive(TipoMensaje.ERROR)
        self.assertEqual(self.dao.obtener_por_id("test").saldo, 0.30)
        self.assertEqual(self.server.total_cartones_vendidos(), 0)
        self.assertIsNone(RoundStore.load_game())

    def test_draw_failure_keeps_all_numbers_available(self):
        self.buy()
        self.start()
        with patch.object(RoundStore, "record_draw", side_effect=sqlite3.OperationalError):
            with self.assertRaises(sqlite3.OperationalError):
                self.server.sacar_y_enviar_bolita()
        self.assertEqual(self.server.gestor.get_bolitas_restantes(), 75)
        self.assertEqual(self.server.gestor.get_historial_ordenado(), [])
        self.assertEqual(len(set(self.draw(75))), 75)

    def test_deleted_player_cannot_leave_cards_behind(self):
        cards = self.buy()
        self.assertFalse(self.server.delete_player("test"))
        self.assertFalse(self.dao.eliminar_usuario("test"))
        self.restart()
        self.assertEqual(self.receive(TipoMensaje.CARTONES_ASIGNADOS), cards)
        self.server.reiniciar_ronda()
        self.receive(TipoMensaje.NUEVA_RONDA)
        self.assertTrue(self.server.delete_player("test"))
        self.assertTrue(self.dao.registrar_usuario(Usuario("test", "Luis"), self.password))
        self.assertEqual(RoundStore.load_cards(), [])

    def test_restore_game_and_reset_with_same_cards(self):
        cards = self.buy(2)
        self.server.premio_partida = 3.50
        self.server.iniciar_partida(TipoJuego.DIAGONAL)
        self.receive(TipoMensaje.INICIO_JUEGO)
        history = self.draw(15)
        self.restart()
        self.assertEqual(self.receive(TipoMensaje.CARTONES_ASIGNADOS), cards)
        self.assertEqual(self.receive(TipoMensaje.INICIO_JUEGO)["modalidad"], "DIAGONAL")
        self.assertEqual(self.receive(TipoMensaje.BOLITA)["historial"], history)
        self.assertEqual(self.server.premio_partida, 3.50)
        self.assertEqual(self.dao.obtener_por_id("test").saldo, 0.10)
        self.assertEqual(set(history + self.draw(60)), set(range(1, 76)))
        self.server.reiniciar_ronda(conservar_cartones=True)
        self.receive(TipoMensaje.NUEVA_RONDA)
        self.assertEqual(self.server.gestor.get_historial_ordenado(), [])
        self.assertEqual(self.server.gestor.get_historial_bolitas(), set())
        self.assertEqual(self.server.total_cartones_vendidos(), 2)
        settings, started, draws = RoundStore.load_game()
        self.assertFalse(started)
        self.assertEqual(draws, [])
        self.assertEqual(settings.mode, TipoJuego.DIAGONAL)
        self.server.cambiar_modalidad(TipoJuego.CUATRO_ESQUINAS)
        self.assertEqual(self.server.gestor.get_modalidad_activa(), TipoJuego.CUATRO_ESQUINAS)

    def test_restart_after_sales_keeps_terms_without_starting_the_draw(self):
        self.server.configurar_montos(0.10, 2.50)
        cards = self.buy()
        self.server.cambiar_modalidad(TipoJuego.DIAGONAL)
        self.receive(TipoMensaje.CONFIG_PARTIDA)
        self.restart()
        self.assertEqual(self.receive(TipoMensaje.CARTONES_ASIGNADOS), cards)
        self.assertFalse(self.server.gestor.is_partida_en_curso())
        self.assertEqual(self.server.premio_partida, 2.50)
        self.assertEqual(self.server.gestor.get_modalidad_activa(), TipoJuego.DIAGONAL)
        self.buy(2)
        self.assertEqual(self.dao.obtener_por_id("test").saldo, 0)

    def test_pending_sales_keep_new_amounts_but_cannot_pay_out(self):
        cards = self.buy()
        self.server.configurar_montos(0.05, 3.75)
        self.assertFalse(self.dao.acreditar_premio("test", 3.75, winning_serial=cards[0]["serial"]))
        self.restart()
        self.assertEqual(self.receive(TipoMensaje.CARTONES_ASIGNADOS), cards)
        self.assertEqual((self.server.precio_carton, self.server.premio_partida), (0.05, 3.75))
        self.buy(1)
        self.assertEqual(self.dao.obtener_por_id("test").saldo, 0.15)
        self.start()
        self.server.configurar_montos(1, 4)
        self.assertEqual((self.server.precio_carton, self.server.premio_partida), (0.05, 3.75))
        self.server.reiniciar_ronda(conservar_cartones=True)
        self.receive(TipoMensaje.NUEVA_RONDA)
        self.restart()
        self.assertEqual(len(self.receive(TipoMensaje.CARTONES_ASIGNADOS)), 2)
        self.assertFalse(self.server.gestor.is_partida_en_curso())
        self.assertEqual(self.server.premio_partida, 3.75)

    def test_upgrade_existing_game_preserves_draws_and_balances(self):
        cards = self.buy()
        self.start()
        numbers = self.draw(7)
        with ConexionSQLite.transaction() as conn:
            conn.execute("ALTER TABLE active_round RENAME TO previous_round")
            conn.execute("""CREATE TABLE active_round (
                id INTEGER PRIMARY KEY, mode TEXT NOT NULL,
                price_cents INTEGER NOT NULL, prize_cents INTEGER NOT NULL)""")
            conn.execute("""INSERT INTO active_round
                SELECT id, mode, price_cents, prize_cents FROM previous_round""")
            conn.execute("DROP TABLE previous_round")
        self.restart()
        self.assertEqual(self.receive(TipoMensaje.CARTONES_ASIGNADOS), cards)
        self.receive(TipoMensaje.INICIO_JUEGO)
        self.assertEqual(self.receive(TipoMensaje.BOLITA)["historial"], numbers)
        self.assertEqual(self.dao.obtener_por_id("test").saldo, 0.20)
        self.assertEqual(len(set(numbers + self.draw(68))), 75)

    def test_simultaneous_claims_pay_only_one_player(self):
        second = Usuario("second", "Luis", saldo=0.30)
        self.assertTrue(self.dao.registrar_usuario(second, self.password))
        inbox = Queue()
        other = ClienteTCP(on_mensaje=inbox.put)
        other.conectar("127.0.0.1", self.server._server_socket.getsockname()[1])
        self.addCleanup(other.desconectar)
        other.enviar_login("second", self.password)
        self.assertEqual(inbox.get(timeout=3).tipo, TipoMensaje.LOGIN_OK)
        self.assertEqual(inbox.get(timeout=3).tipo, TipoMensaje.CONFIG_PARTIDA)
        serial = self.buy()[0]["serial"]
        other.comprar_cartones(1)
        other_serial = inbox.get(timeout=3).obtener_datos()[0]["serial"]
        self.assertEqual(inbox.get(timeout=3).tipo, TipoMensaje.ACTUALIZAR_SALDO)
        self.start()
        self.assertEqual(inbox.get(timeout=3).tipo, TipoMensaje.INICIO_JUEGO)
        for number in self.draw(75):
            self.assertEqual(inbox.get(timeout=3).obtener_datos()["numero"], number)

        ready = Barrier(2, timeout=3)

        def claim(client, card):
            ready.wait()
            return client.cantar_bingo(card)

        with ThreadPoolExecutor(max_workers=2) as pool:
            one = pool.submit(claim, self.client, serial)
            two = pool.submit(claim, other, other_serial)
            self.assertTrue(one.result() and two.result())

        winners = []
        for player, queue in (("test", self.messages), ("second", inbox)):
            messages = [queue.get(timeout=3), queue.get(timeout=3)]
            result, = [m.obtener_datos() for m in messages if m.tipo == TipoMensaje.GANADOR]
            winners.append(result)
            won = result["id"] == player
            self.assertIn(TipoMensaje.ACTUALIZAR_SALDO if won else TipoMensaje.BINGO_INVALIDO,
                          [m.tipo for m in messages])
            self.assertEqual(self.dao.obtener_por_id(player).saldo, 1.40 if won else 0.20)
        self.assertEqual(winners[0], winners[1])
        self.assertEqual(winners[0]["serial"], {"test": serial, "second": other_serial}[winners[0]["id"]])
        self.assertIsNone(RoundStore.load_game())

    def test_two_players_receive_one_winner(self):
        player = Usuario("second", "Luis", saldo=0.30)
        self.assertTrue(self.dao.registrar_usuario(player, self.password))
        other_messages = Queue()
        other = ClienteTCP(on_mensaje=other_messages.put)
        other.conectar("127.0.0.1", self.server._server_socket.getsockname()[1])
        self.addCleanup(other.desconectar)

        def receive_other(expected):
            message = other_messages.get(timeout=3)
            self.assertEqual(message.tipo, expected)
            return message.obtener_datos()

        other.enviar_login("second", self.password)
        receive_other(TipoMensaje.LOGIN_OK)
        receive_other(TipoMensaje.CONFIG_PARTIDA)
        serial = self.buy()[0]["serial"]
        other.comprar_cartones(1)
        other_serial = receive_other(TipoMensaje.CARTONES_ASIGNADOS)[0]["serial"]
        receive_other(TipoMensaje.ACTUALIZAR_SALDO)
        self.start()
        receive_other(TipoMensaje.INICIO_JUEGO)
        self.client.cantar_bingo(serial)
        self.receive(TipoMensaje.BINGO_INVALIDO)
        for number in self.draw(75):
            self.assertEqual(receive_other(TipoMensaje.BOLITA)["numero"], number)

        other.cantar_bingo(serial)
        receive_other(TipoMensaje.BINGO_INVALIDO)
        self.client.cantar_bingo(serial)
        self.receive(TipoMensaje.ACTUALIZAR_SALDO)
        self.assertEqual(self.receive(TipoMensaje.GANADOR), receive_other(TipoMensaje.GANADOR))
        other.cantar_bingo(other_serial)
        receive_other(TipoMensaje.BINGO_INVALIDO)
        self.assertEqual(self.dao.obtener_por_id("test").saldo, 1.40)
        self.assertEqual(self.dao.obtener_por_id("second").saldo, 0.20)

    def test_last_draw_allows_claim_and_retry_after_payment_failure(self):
        serial = self.buy()[0]["serial"]
        self.start()
        self.draw(75)
        self.assertEqual(self.server.sacar_y_enviar_bolita(), -1)
        self.assertTrue(self.server.gestor.is_partida_en_curso())

        # Fail after updating the balance, before the transaction commits.
        with patch.object(RoundStore, "clear", side_effect=sqlite3.OperationalError):
            self.client.cantar_bingo(serial)
            self.assertEqual(self.receive(TipoMensaje.ERROR)["codigo"], "PAYOUT_FAILED")
        with patch.object(self.server.dao, "acreditar_premio", return_value=False):
            self.client.cantar_bingo(serial)
            self.receive(TipoMensaje.ERROR)

        self.assertEqual(self.dao.obtener_por_id("test").saldo, 0.20)
        self.assertEqual(self.server.total_cartones_vendidos(), 1)
        self.client.cantar_bingo(serial)
        self.assertEqual(self.receive(TipoMensaje.ACTUALIZAR_SALDO)["saldo"], 1.40)
        self.assertEqual(self.receive(TipoMensaje.GANADOR)["serial"], serial)
        self.client.cantar_bingo(serial)
        self.receive(TipoMensaje.BINGO_INVALIDO)
        self.restart()
        self.assertEqual(self.dao.obtener_por_id("test").saldo, 1.40)
        self.assertFalse(self.server.gestor.is_partida_en_curso())
        self.assertEqual(self.server.total_cartones_vendidos(), 0)


if __name__ == "__main__":
    unittest.main()
