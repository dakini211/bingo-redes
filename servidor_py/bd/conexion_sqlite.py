"""Administra la conexión a la base de datos SQLite del servidor."""

import sqlite3
import sys
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Optional


def ruta_bd() -> str:
    """El ejecutable portátil usa su carpeta incluso al abrirlo desde un acceso directo."""
    if getattr(sys, "frozen", False):
        return str(Path(sys.executable).with_name("bingo.db"))
    return "bingo.db"


class ConexionSQLite:
    """Conexión Singleton a SQLite e inicialización del esquema."""

    URL_BD: str = ruta_bd()
    _conexion: Optional[sqlite3.Connection] = None
    _lock = threading.Lock()

    @classmethod
    def get_conexion(cls) -> sqlite3.Connection:
        """Obtiene la conexión activa a SQLite; si no existe o está cerrada, la abre."""
        with cls._lock:
            if cls._conexion is None:
                cls._conexion = sqlite3.connect(cls.URL_BD, check_same_thread=False)
                cls._conexion.execute("PRAGMA foreign_keys = ON")
                cls._conexion.row_factory = sqlite3.Row
            return cls._conexion

    @classmethod
    def inicializar_bd(cls) -> None:
        """Crea las tablas necesarias si aún no existen en la base de datos."""
        sql_usuarios = """
            CREATE TABLE IF NOT EXISTS usuarios (
                id TEXT PRIMARY KEY,
                password TEXT NOT NULL,
                nombre TEXT NOT NULL,
                telefono TEXT,
                saldo REAL NOT NULL DEFAULT 0.0,
                es_admin INTEGER NOT NULL DEFAULT 0
            );
        """
        with cls.transaction() as conn:
            conn.execute(sql_usuarios)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS active_cards (
                    serial TEXT PRIMARY KEY,
                    player_id TEXT NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,
                    numbers TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS active_round (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    mode TEXT NOT NULL,
                    price_cents INTEGER NOT NULL CHECK (price_cents > 0),
                    prize_cents INTEGER NOT NULL CHECK (prize_cents > 0),
                    started INTEGER NOT NULL DEFAULT 1 CHECK (started IN (0, 1))
                )
            """)
            # Las filas de la versión anterior siempre eran partidas iniciadas.
            columnas = {row["name"] for row in conn.execute("PRAGMA table_info(active_round)")}
            if "started" not in columnas:
                conn.execute(
                    "ALTER TABLE active_round ADD COLUMN started INTEGER NOT NULL "
                    "DEFAULT 1 CHECK (started IN (0, 1))"
                )
            conn.execute("""
                CREATE TABLE IF NOT EXISTS draws (
                    position INTEGER PRIMARY KEY,
                    number INTEGER NOT NULL UNIQUE CHECK (number BETWEEN 1 AND 75)
                )
            """)

    @classmethod
    @contextmanager
    def transaction(cls):
        """Reserva la escritura antes de leer el saldo para evitar cobros simultáneos."""
        conn = cls.get_conexion()
        with cls._lock, conn:
            conn.execute("BEGIN IMMEDIATE")
            yield conn

    @classmethod
    def cerrar_conexion(cls) -> None:
        """Cierra la conexión activa si se encuentra abierta."""
        with cls._lock:
            if cls._conexion is not None:
                cls._conexion.close()
                cls._conexion = None
