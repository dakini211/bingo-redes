"""Administra la conexión a la base de datos SQLite del servidor."""

import sqlite3
import threading
from typing import Optional


class ConexionSQLite:
    """Conexión Singleton a SQLite e inicialización del esquema."""

    URL_BD: str = "bingo.db"
    _conexion: Optional[sqlite3.Connection] = None
    _lock = threading.Lock()

    @classmethod
    def get_conexion(cls) -> sqlite3.Connection:
        """Obtiene la conexión activa a SQLite; si no existe o está cerrada, la abre."""
        with cls._lock:
            if cls._conexion is None:
                cls._conexion = sqlite3.connect(cls.URL_BD, check_same_thread=False)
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
        conn = cls.get_conexion()
        with cls._lock:
            conn.execute(sql_usuarios)
            conn.commit()

    @classmethod
    def cerrar_conexion(cls) -> None:
        """Cierra la conexión activa si se encuentra abierta."""
        with cls._lock:
            if cls._conexion is not None:
                cls._conexion.close()
                cls._conexion = None
