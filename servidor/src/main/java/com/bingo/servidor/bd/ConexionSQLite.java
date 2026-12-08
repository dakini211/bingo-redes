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

    private static String urlBd = "jdbc:sqlite:bingo.db";

    private ConexionSQLite() {
        // Evita instanciación directa (patrón Singleton)
    }

    /**
     * Configura la URL JDBC de la base de datos (útil para pruebas automatizadas).
     *
     * @param nuevaUrl URL JDBC de SQLite.
     */
    public static synchronized void setUrlBd(String nuevaUrl) {
        if (nuevaUrl != null && !nuevaUrl.isBlank()) {
            urlBd = nuevaUrl;
        }
    }

    /**
     * Abre y devuelve una conexión independiente a SQLite con espera ante bloqueos,
     * segura para usarse dentro de bloques try-with-resources desde múltiples hilos.
     *
     * @return instancia de {@link Connection} lista para operar.
     * @throws SQLException si ocurre un error al conectar con el archivo de BD.
     */
    public static Connection getConexion() throws SQLException {
        Connection conn = DriverManager.getConnection(urlBd);
        try (Statement stmt = conn.createStatement()) {
            stmt.execute("PRAGMA busy_timeout = 5000;");
        }
        return conn;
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
     * Método de compatibilidad para el cierre ordenado del servidor.
     * Las conexiones se cierran automáticamente en cada operación try-with-resources.
     */
    public static synchronized void cerrarConexion() {
        // Sin conexión compartida persistente que cerrar
    }
}
