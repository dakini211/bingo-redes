package com.bingo.servidor.bd;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.sql.Statement;

/**
 * Administra la conexión a la base de datos SQLite del servidor
 * y se encarga de inicializar el esquema de tablas requerido.
 */
public class ConexionSQLite {

    private static final String URL_BD = "jdbc:sqlite:bingo.db";
    private static Connection conexion = null;

    private ConexionSQLite() {
        // Evita instanciación directa (patrón Singleton)
    }

    /**
     * Obtiene la conexión activa a SQLite. Si no existe o está cerrada, la abre.
     *
     * @return instancia de {@link Connection} lista para operar.
     * @throws SQLException si ocurre un error al conectar con el archivo de BD.
     */
    public static synchronized Connection getConexion() throws SQLException {
        if (conexion == null || conexion.isClosed()) {
            conexion = DriverManager.getConnection(URL_BD);
        }
        return conexion;
    }

    /**
     * Crea las tablas necesarias si aún no existen en la base de datos.
     * Debe llamarse una vez al iniciar el servidor.
     */
    public static void inicializarBD() {
        String sqlUsuarios = """
                CREATE TABLE IF NOT EXISTS usuarios (
                    id TEXT PRIMARY KEY,
                    password TEXT NOT NULL,
                    nombre TEXT NOT NULL,
                    telefono TEXT,
                    saldo REAL NOT NULL DEFAULT 0.0,
                    es_admin INTEGER NOT NULL DEFAULT 0
                );
                """;

        try (Connection conn = getConexion();
             Statement stmt = conn.createStatement()) {
            stmt.execute(sqlUsuarios);
        } catch (SQLException e) {
            throw new RuntimeException("Error al inicializar la base de datos SQLite", e);
        }
    }

    /**
     * Cierra la conexión activa si se encuentra abierta.
     */
    public static synchronized void cerrarConexion() {
        try {
            if (conexion != null && !conexion.isClosed()) {
                conexion.close();
            }
        } catch (SQLException e) {
            System.err.println("Error al cerrar la conexión SQLite: " + e.getMessage());
        }
    }
}
