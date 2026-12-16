"""Durable state of the current game. Card sales and payouts share a transaction with balances."""

import json
import sqlite3
from typing import Iterable

from comun_py.modelo import Carton, TipoJuego
from servidor_py.bd.conexion_sqlite import ConexionSQLite
from servidor_py.money import cents


class RoundStore:
    @staticmethod
    def save_cards(conn: sqlite3.Connection, player_id: str, cards: Iterable[Carton]) -> None:
        conn.executemany(
            "INSERT INTO active_cards (serial, player_id, numbers) VALUES (?, ?, ?)",
            [(card.serial, player_id, json.dumps(card.numeros)) for card in cards],
        )

    @staticmethod
    def load_cards():
        conn = ConexionSQLite.get_conexion()
        with ConexionSQLite._lock:
            rows = conn.execute("SELECT * FROM active_cards ORDER BY rowid").fetchall()
        return [
            (row["player_id"], Carton(row["serial"], json.loads(row["numbers"])))
            for row in rows
        ]

    @staticmethod
    def start(mode: TipoJuego, price: float, prize: float) -> None:
        with ConexionSQLite.transaction() as conn:
            conn.execute(
                "INSERT INTO active_round (id, mode, price_cents, prize_cents) VALUES (1, ?, ?, ?)",
                (mode.name, cents(price), cents(prize)),
            )

    @staticmethod
    def record_draw(number: int) -> None:
        with ConexionSQLite.transaction() as conn:
            conn.execute("INSERT INTO draws (number) VALUES (?)", (number,))

    @staticmethod
    def load_game():
        conn = ConexionSQLite.get_conexion()
        with ConexionSQLite._lock:
            game = conn.execute("SELECT * FROM active_round WHERE id = 1").fetchone()
            if game is None:
                return None
            history = [row[0] for row in conn.execute("SELECT number FROM draws ORDER BY position")]
        return TipoJuego[game["mode"]], game["price_cents"] / 100, game["prize_cents"] / 100, history

    @staticmethod
    def clear(conn: sqlite3.Connection, keep_cards: bool = False) -> None:
        conn.execute("DELETE FROM draws")
        conn.execute("DELETE FROM active_round")
        if not keep_cards:
            conn.execute("DELETE FROM active_cards")
