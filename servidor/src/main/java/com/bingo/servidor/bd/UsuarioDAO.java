package com.bingo.servidor.bd;

import com.bingo.comun.modelo.Usuario;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.sql.*;
import java.util.ArrayList;
import java.util.List;

/**
 * Objeto de Acceso a Datos (DAO) para la gestión de usuarios en SQLite:
 * registro, autenticación, cobro de cartones y acreditación de premios.
 */
public class UsuarioDAO {

    /**
     * Registra un nuevo usuario en la base de datos con su contraseña hasheada.
     *
     * @param usuario       datos del usuario a registrar.
     * @param passwordPlano contraseña en texto plano que será hasheada con SHA-256.
     * @return true si el registro fue exitoso; false si el ID ya existe o hubo error.
     */
    public boolean registrarUsuario(Usuario usuario, String passwordPlano) {
        if (usuario == null || usuario.getId() == null || usuario.getId().isBlank() || passwordPlano == null) {
            return false;
        }
        String sql = "INSERT INTO usuarios (id, password, nombre, telefono, saldo, es_admin) VALUES (?, ?, ?, ?, ?, ?)";
        try (Connection conn = ConexionSQLite.getConexion();
             PreparedStatement ps = conn.prepareStatement(sql)) {
            ps.setString(1, usuario.getId());
            ps.setString(2, hashPassword(passwordPlano));
            ps.setString(3, usuario.getNombre());
            ps.setString(4, usuario.getTelefono());
            ps.setDouble(5, usuario.getSaldo());
            ps.setInt(6, usuario.isEsAdmin() ? 1 : 0);
            return ps.executeUpdate() > 0;
        } catch (SQLException e) {
            return false;
        }
    }

    /**
     * Valida las credenciales de inicio de sesión de un usuario.
     *
     * @param id            identificador del usuario.
     * @param passwordPlano contraseña ingresada en texto plano.
     * @return el objeto {@link Usuario} si las credenciales son válidas, o null en caso contrario.
     */
    public Usuario validarLogin(String id, String passwordPlano) {
        if (id == null || passwordPlano == null) {
            return null;
        }
        String sql = "SELECT id, nombre, telefono, saldo, es_admin FROM usuarios WHERE id = ? AND password = ?";
        try (Connection conn = ConexionSQLite.getConexion();
             PreparedStatement ps = conn.prepareStatement(sql)) {
            ps.setString(1, id);
            ps.setString(2, hashPassword(passwordPlano));
            try (ResultSet rs = ps.executeQuery()) {
                if (rs.next()) {
                    return mapearUsuario(rs);
                }
            }
        } catch (SQLException e) {
            System.err.println("Error al validar login: " + e.getMessage());
        }
        return null;
    }

    /**
     * Busca un usuario por su identificador único.
     *
     * @param id identificador del usuario.
     * @return el {@link Usuario} encontrado o null si no existe.
     */
    public Usuario obtenerPorId(String id) {
        String sql = "SELECT id, nombre, telefono, saldo, es_admin FROM usuarios WHERE id = ?";
        try (Connection conn = ConexionSQLite.getConexion();
             PreparedStatement ps = conn.prepareStatement(sql)) {
            ps.setString(1, id);
            try (ResultSet rs = ps.executeQuery()) {
                if (rs.next()) {
                    return mapearUsuario(rs);
                }
            }
        } catch (SQLException e) {
            System.err.println("Error al obtener usuario: " + e.getMessage());
        }
        return null;
    }

    /**
     * Lista todos los usuarios registrados en el sistema.
     *
     * @return lista de usuarios.
     */
    public List<Usuario> listarUsuarios() {
        List<Usuario> lista = new ArrayList<>();
        String sql = "SELECT id, nombre, telefono, saldo, es_admin FROM usuarios";
        try (Connection conn = ConexionSQLite.getConexion();
             Statement st = conn.createStatement();
             ResultSet rs = st.executeQuery(sql)) {
            while (rs.next()) {
                lista.add(mapearUsuario(rs));
            }
        } catch (SQLException e) {
            System.err.println("Error al listar usuarios: " + e.getMessage());
        }
        return lista;
    }

    /**
     * Actualiza los datos editables de un usuario existente.
     *
     * @param usuario objeto con los nuevos valores.
     * @return true si se actualizó el registro.
     */
    public boolean actualizarUsuario(Usuario usuario) {
        String sql = "UPDATE usuarios SET nombre = ?, telefono = ?, saldo = ?, es_admin = ? WHERE id = ?";
        try (Connection conn = ConexionSQLite.getConexion();
             PreparedStatement ps = conn.prepareStatement(sql)) {
            ps.setString(1, usuario.getNombre());
            ps.setString(2, usuario.getTelefono());
            ps.setDouble(3, usuario.getSaldo());
            ps.setInt(4, usuario.isEsAdmin() ? 1 : 0);
            ps.setString(5, usuario.getId());
            return ps.executeUpdate() > 0;
        } catch (SQLException e) {
            System.err.println("Error al actualizar usuario: " + e.getMessage());
            return false;
        }
    }

    /**
     * Descuenta el monto de compra de cartones de forma atómica,
     * verificando en la misma consulta que el saldo sea suficiente.
     *
     * @param idUsuario identificador del comprador.
     * @param monto     monto total a descontar (debe ser positivo).
     * @return true si el cobro se realizó; false si no tiene saldo suficiente o hubo error.
     */
    public boolean cobrarCartones(String idUsuario, double monto) {
        if (monto <= 0) return false;
        String sql = "UPDATE usuarios SET saldo = saldo - ? WHERE id = ? AND saldo >= ?";
        try (Connection conn = ConexionSQLite.getConexion();
             PreparedStatement ps = conn.prepareStatement(sql)) {
            ps.setDouble(1, monto);
            ps.setString(2, idUsuario);
            ps.setDouble(3, monto);
            return ps.executeUpdate() > 0;
        } catch (SQLException e) {
            System.err.println("Error al cobrar cartones: " + e.getMessage());
            return false;
        }
    }

    /**
     * Acredita el monto de un premio al saldo del usuario ganador.
     *
     * @param idUsuario identificador del ganador.
     * @param premio    monto del premio (debe ser positivo).
     * @return true si la acreditación fue exitosa.
     */
    public boolean acreditarPremio(String idUsuario, double premio) {
        if (premio <= 0) return false;
        String sql = "UPDATE usuarios SET saldo = saldo + ? WHERE id = ?";
        try (Connection conn = ConexionSQLite.getConexion();
             PreparedStatement ps = conn.prepareStatement(sql)) {
            ps.setDouble(1, premio);
            ps.setString(2, idUsuario);
            return ps.executeUpdate() > 0;
        } catch (SQLException e) {
            System.err.println("Error al acreditar premio: " + e.getMessage());
            return false;
        }
    }

    /**
     * Elimina un usuario de la base de datos por su identificador.
     *
     * @param id identificador del usuario a eliminar.
     * @return true si se eliminó el registro.
     */
    public boolean eliminarUsuario(String id) {
        if (id == null || id.isBlank()) return false;
        String sql = "DELETE FROM usuarios WHERE id = ?";
        try (Connection conn = ConexionSQLite.getConexion();
             PreparedStatement ps = conn.prepareStatement(sql)) {
            ps.setString(1, id);
            return ps.executeUpdate() > 0;
        } catch (SQLException e) {
            System.err.println("Error al eliminar usuario: " + e.getMessage());
            return false;
        }
    }

    /**
     * Ajusta el saldo de un usuario de forma atómica en SQLite.
     * Si delta es negativo, garantiza que el saldo resultante no sea menor a cero.
     *
     * @param idUsuario identificador del usuario.
     * @param delta     monto a sumar (positivo) o restar (negativo).
     * @return true si el ajuste se realizó exitosamente.
     */
    public boolean ajustarSaldo(String idUsuario, double delta) {
        if (idUsuario == null || idUsuario.isBlank() || Double.isNaN(delta) || Double.isInfinite(delta)) {
            return false;
        }
        String sql = delta < 0
                ? "UPDATE usuarios SET saldo = saldo + ? WHERE id = ? AND saldo + ? >= 0"
                : "UPDATE usuarios SET saldo = saldo + ? WHERE id = ?";
        try (Connection conn = ConexionSQLite.getConexion();
             PreparedStatement ps = conn.prepareStatement(sql)) {
            ps.setDouble(1, delta);
            ps.setString(2, idUsuario);
            if (delta < 0) {
                ps.setDouble(3, delta);
            }
            return ps.executeUpdate() > 0;
        } catch (SQLException e) {
            System.err.println("Error al ajustar saldo: " + e.getMessage());
            return false;
        }
    }

    /**
     * Actualiza la contraseña de un usuario aplicando hash SHA-256.
     *
     * @param idUsuario          identificador del usuario.
     * @param nuevaPasswordPlano nueva contraseña en texto plano.
     * @return true si la contraseña fue actualizada.
     */
    public boolean actualizarPassword(String idUsuario, String nuevaPasswordPlano) {
        if (idUsuario == null || idUsuario.isBlank() || nuevaPasswordPlano == null || nuevaPasswordPlano.isBlank()) {
            return false;
        }
        String sql = "UPDATE usuarios SET password = ? WHERE id = ?";
        try (Connection conn = ConexionSQLite.getConexion();
             PreparedStatement ps = conn.prepareStatement(sql)) {
            ps.setString(1, hashPassword(nuevaPasswordPlano));
            ps.setString(2, idUsuario);
            return ps.executeUpdate() > 0;
        } catch (SQLException e) {
            System.err.println("Error al actualizar contraseña: " + e.getMessage());
            return false;
        }
    }

    private Usuario mapearUsuario(ResultSet rs) throws SQLException {
        return new Usuario(
                rs.getString("id"),
                rs.getString("nombre"),
                rs.getString("telefono"),
                rs.getDouble("saldo"),
                rs.getInt("es_admin") == 1
        );
    }

    private String hashPassword(String passwordPlano) {
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            byte[] hash = md.digest(passwordPlano.getBytes(StandardCharsets.UTF_8));
            StringBuilder hex = new StringBuilder();
            for (byte b : hash) {
                hex.append(String.format("%02x", b));
            }
            return hex.toString();
        } catch (NoSuchAlgorithmException e) {
            throw new RuntimeException("SHA-256 no disponible", e);
        }
    }
}
