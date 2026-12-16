"""Objeto de Acceso a Datos (DAO) para la gestión de usuarios en SQLite."""

import hashlib
import sqlite3
from typing import List, Optional, Sequence

from comun_py.modelo import Carton, Usuario
from servidor_py.bd.conexion_sqlite import ConexionSQLite
from servidor_py.bd.round_store import RoundSettings, RoundStore
from servidor_py.money import LIMITE_CENTAVOS, cents


class UsuarioDAO:
    """Gestiona registro, autenticación, cobro de cartones y acreditación de premios."""

    def registrar_usuario(self, usuario: Usuario, password_plano: str) -> bool:
        """Registra un nuevo usuario con su contraseña hasheada en SHA-256."""
        sql = """
            INSERT INTO usuarios (id, password, nombre, telefono, saldo, es_admin)
            VALUES (?, ?, ?, ?, ?, ?)
        """
        try:
            saldo = cents(usuario.saldo)
            if saldo < 0:
                return False
            with ConexionSQLite.transaction() as conn:
                cursor = conn.execute(
                    sql,
                    (
                        usuario.id,
                        self._hash_password(password_plano),
                        usuario.nombre,
                        usuario.telefono,
                        saldo / 100,
                        1 if usuario.es_admin else 0,
                    ),
                )
                return cursor.rowcount > 0
        except (ValueError, sqlite3.Error):
            return False

    def validar_login(self, id_usuario: str, password_plano: str) -> Optional[Usuario]:
        """Valida credenciales de inicio de sesión y devuelve el Usuario o None."""
        sql = "SELECT id, nombre, telefono, saldo, es_admin FROM usuarios WHERE id = ? AND password = ?"
        conn = ConexionSQLite.get_conexion()
        with ConexionSQLite._lock:
            row = conn.execute(sql, (id_usuario, self._hash_password(password_plano))).fetchone()
        return self._mapear_usuario(row) if row else None

    def obtener_por_id(self, id_usuario: str) -> Optional[Usuario]:
        """Busca un usuario por su identificador único."""
        sql = "SELECT id, nombre, telefono, saldo, es_admin FROM usuarios WHERE id = ?"
        conn = ConexionSQLite.get_conexion()
        with ConexionSQLite._lock:
            row = conn.execute(sql, (id_usuario,)).fetchone()
        return self._mapear_usuario(row) if row else None

    def listar_usuarios(self) -> List[Usuario]:
        """Lista todos los usuarios registrados en el sistema."""
        sql = "SELECT id, nombre, telefono, saldo, es_admin FROM usuarios"
        conn = ConexionSQLite.get_conexion()
        with ConexionSQLite._lock:
            rows = conn.execute(sql).fetchall()
        return [self._mapear_usuario(row) for row in rows]

    def actualizar_usuario(self, usuario: Usuario) -> bool:
        """Actualiza los datos editables de un usuario existente."""
        sql = "UPDATE usuarios SET nombre = ?, telefono = ?, saldo = ?, es_admin = ? WHERE id = ?"
        saldo = cents(usuario.saldo)
        if saldo < 0:
            return False
        with ConexionSQLite.transaction() as conn:
            cursor = conn.execute(
                sql,
                (usuario.nombre, usuario.telefono, saldo / 100, int(usuario.es_admin), usuario.id),
            )
            return cursor.rowcount > 0

    @staticmethod
    def _modificar_saldo(conn: sqlite3.Connection, id_usuario: str, cambio_centavos: int) -> bool:
        row = conn.execute("SELECT saldo FROM usuarios WHERE id = ?", (id_usuario,)).fetchone()
        if row is None:
            return False
        saldo = cents(row["saldo"], stored=True) + cambio_centavos
        if not 0 <= saldo < LIMITE_CENTAVOS:
            return False
        conn.execute("UPDATE usuarios SET saldo = ? WHERE id = ?", (saldo / 100, id_usuario))
        return True

    def cobrar_cartones(
        self, id_usuario: str, monto: float, *, cards: Sequence[Carton] = (),
        settings: Optional[RoundSettings] = None,
    ) -> bool:
        """El cobro se confirma solo si se guardan todos los cartones."""
        costo = cents(monto)
        if costo <= 0:
            return False
        with ConexionSQLite.transaction() as conn:
            if not self._modificar_saldo(conn, id_usuario, -costo):
                return False
            if settings is not None:
                RoundStore.save_settings(conn, settings, started=False)
            RoundStore.save_cards(conn, id_usuario, cards)
            return True

    def acreditar_premio(self, id_usuario: str, premio: float, *, winning_serial: Optional[str] = None) -> bool:
        """Al pagar un bingo, el abono y el cierre se guardan en la misma transacción."""
        abono = cents(premio)
        if abono <= 0:
            return False
        with ConexionSQLite.transaction() as conn:
            if winning_serial is not None:
                carton_activo = conn.execute(
                    "SELECT 1 FROM active_cards WHERE serial = ? AND player_id = ? "
                    "AND EXISTS (SELECT 1 FROM active_round WHERE started = 1)",
                    (winning_serial, id_usuario),
                ).fetchone()
                if not carton_activo:
                    return False
            if not self._modificar_saldo(conn, id_usuario, abono):
                return False
            if winning_serial is not None:
                RoundStore.clear(conn)
            return True

    def eliminar_usuario(self, id_usuario: str) -> bool:
        with ConexionSQLite.transaction() as conn:
            cursor = conn.execute(
                "DELETE FROM usuarios WHERE id = ? "
                "AND NOT EXISTS (SELECT 1 FROM active_cards WHERE player_id = ?)",
                (id_usuario, id_usuario),
            )
            return cursor.rowcount > 0

    def actualizar_password(self, id_usuario: str, password_plano: str) -> bool:
        """Actualiza la contraseña hasheada de un usuario existente."""
        if not password_plano:
            return False
        sql = "UPDATE usuarios SET password = ? WHERE id = ?"
        with ConexionSQLite.transaction() as conn:
            cursor = conn.execute(sql, (self._hash_password(password_plano), id_usuario))
            return cursor.rowcount > 0

    def ajustar_saldo(self, id_usuario: str, delta: float) -> bool:
        with ConexionSQLite.transaction() as conn:
            return self._modificar_saldo(conn, id_usuario, cents(delta))

    @staticmethod
    def _mapear_usuario(row: sqlite3.Row) -> Usuario:
        return Usuario(
            id=row["id"],
            nombre=row["nombre"],
            telefono=row["telefono"] or "",
            saldo=cents(row["saldo"], stored=True) / 100,
            es_admin=bool(row["es_admin"]),
        )

    @staticmethod
    def _hash_password(password_plano: str) -> str:
        return hashlib.sha256(password_plano.encode("utf-8")).hexdigest()
