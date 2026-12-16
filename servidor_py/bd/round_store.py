"""Guarda los cartones, las condiciones de venta y el orden del sorteo en SQLite."""

import json
import sqlite3
from typing import Iterable, NamedTuple, Optional

from comun_py.modelo import Carton, TipoJuego
from servidor_py.bd.conexion_sqlite import ConexionSQLite
from servidor_py.money import cents


class RoundSettings(NamedTuple):
    mode: TipoJuego
    price: float
    prize: float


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
    def save_settings(conn: sqlite3.Connection, settings: RoundSettings, *, started: bool) -> None:
        # La fila única admite cambios durante la venta. El sorteo fija sus valores.
        cursor = conn.execute(
            """INSERT INTO active_round (id, mode, price_cents, prize_cents, started)
               VALUES (1, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET
                   mode = excluded.mode, price_cents = excluded.price_cents,
                   prize_cents = excluded.prize_cents, started = excluded.started
               WHERE active_round.started = 0""",
            (settings.mode.name, cents(settings.price), cents(settings.prize), started),
        )
        if not cursor.rowcount:
            raise sqlite3.IntegrityError("La partida ya está en curso")

    @staticmethod
    def record_draw(number: int) -> None:
        with ConexionSQLite.transaction() as conn:
            conn.execute("INSERT INTO draws (number) VALUES (?)", (number,))

    @staticmethod
    def load_game() -> Optional[tuple[RoundSettings, bool, list[int]]]:
        conn = ConexionSQLite.get_conexion()
        with ConexionSQLite._lock:
            game = conn.execute("SELECT * FROM active_round WHERE id = 1").fetchone()
            if game is None:
                return None
            history = [row[0] for row in conn.execute("SELECT number FROM draws ORDER BY position")]
        settings = RoundSettings(TipoJuego[game["mode"]], game["price_cents"] / 100, game["prize_cents"] / 100)
        return settings, bool(game["started"]), history

    @staticmethod
    def clear(conn: sqlite3.Connection, keep_cards: bool = False) -> None:
        conn.execute("DELETE FROM draws")
        if keep_cards and conn.execute("SELECT 1 FROM active_cards LIMIT 1").fetchone():
            conn.execute("UPDATE active_round SET started = 0")
        else:
            conn.execute("DELETE FROM active_round")
            conn.execute("DELETE FROM active_cards")
