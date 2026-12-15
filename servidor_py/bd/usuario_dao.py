"""Objeto de Acceso a Datos (DAO) para la gestión de usuarios en SQLite."""

import hashlib
import sqlite3
from typing import List, Optional

from servidor_py.bd.conexion_sqlite import ConexionSQLite
from comun_py.modelo import Usuario


class UsuarioDAO:
    """Gestiona registro, autenticación, cobro de cartones y acreditación de premios."""

    def registrar_usuario(self, usuario: Usuario, password_plano: str) -> bool:
        """Registra un nuevo usuario con su contraseña hasheada en SHA-256."""
        sql = """
            INSERT INTO usuarios (id, password, nombre, telefono, saldo, es_admin)
            VALUES (?, ?, ?, ?, ?, ?)
        """
        try:
            conn = ConexionSQLite.get_conexion()
            with ConexionSQLite._lock:
                cursor = conn.execute(
                    sql,
                    (
                        usuario.id,
                        self._hash_password(password_plano),
                        usuario.nombre,
                        usuario.telefono,
                        usuario.saldo,
                        1 if usuario.es_admin else 0,
                    ),
                )
                conn.commit()
                return cursor.rowcount > 0
        except sqlite3.Error:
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
        conn = ConexionSQLite.get_conexion()
        with ConexionSQLite._lock:
            cursor = conn.execute(
                sql,
                (
                    usuario.nombre,
                    usuario.telefono,
                    usuario.saldo,
                    1 if usuario.es_admin else 0,
                    usuario.id,
                ),
            )
            conn.commit()
            return cursor.rowcount > 0

    def cobrar_cartones(self, id_usuario: str, monto: float) -> bool:
        """Descuenta el monto de compra de forma atómica si el saldo es suficiente."""
        if monto <= 0:
            return False
        sql = "UPDATE usuarios SET saldo = saldo - ? WHERE id = ? AND saldo >= ?"
        conn = ConexionSQLite.get_conexion()
        with ConexionSQLite._lock:
            cursor = conn.execute(sql, (monto, id_usuario, monto))
            conn.commit()
            return cursor.rowcount > 0

    def acreditar_premio(self, id_usuario: str, premio: float) -> bool:
        """Acredita el monto de un premio al saldo del usuario ganador."""
        if premio <= 0:
            return False
        sql = "UPDATE usuarios SET saldo = saldo + ? WHERE id = ?"
        conn = ConexionSQLite.get_conexion()
        with ConexionSQLite._lock:
            cursor = conn.execute(sql, (premio, id_usuario))
            conn.commit()
            return cursor.rowcount > 0

    def eliminar_usuario(self, id_usuario: str) -> bool:
        """Elimina un usuario por su identificador."""
        sql = "DELETE FROM usuarios WHERE id = ?"
        conn = ConexionSQLite.get_conexion()
        with ConexionSQLite._lock:
            cursor = conn.execute(sql, (id_usuario,))
            conn.commit()
            return cursor.rowcount > 0

    def actualizar_password(self, id_usuario: str, password_plano: str) -> bool:
        """Actualiza la contraseña hasheada de un usuario existente."""
        if not password_plano:
            return False
        sql = "UPDATE usuarios SET password = ? WHERE id = ?"
        conn = ConexionSQLite.get_conexion()
        with ConexionSQLite._lock:
            cursor = conn.execute(sql, (self._hash_password(password_plano), id_usuario))
            conn.commit()
            return cursor.rowcount > 0

    def ajustar_saldo(self, id_usuario: str, delta: float) -> bool:
        """Ajusta el saldo de forma atómica evitando que quede negativo en cobros."""
        conn = ConexionSQLite.get_conexion()
        with ConexionSQLite._lock:
            if delta < 0:
                sql = "UPDATE usuarios SET saldo = saldo + ? WHERE id = ? AND saldo + ? >= 0"
                cursor = conn.execute(sql, (delta, id_usuario, delta))
            else:
                sql = "UPDATE usuarios SET saldo = saldo + ? WHERE id = ?"
                cursor = conn.execute(sql, (delta, id_usuario))
            conn.commit()
            return cursor.rowcount > 0

    @staticmethod
    def _mapear_usuario(row: sqlite3.Row) -> Usuario:
        return Usuario(
            id=row["id"],
            nombre=row["nombre"],
            telefono=row["telefono"] or "",
            saldo=float(row["saldo"]),
            es_admin=bool(row["es_admin"]),
        )

    @staticmethod
    def _hash_password(password_plano: str) -> str:
        return hashlib.sha256(password_plano.encode("utf-8")).hexdigest()
