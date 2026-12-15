package com.bingo.servidor;

import com.bingo.comun.logica.ValidadorCarton;
import com.bingo.comun.modelo.Carton;
import com.bingo.comun.modelo.TipoJuego;
import com.bingo.comun.modelo.Usuario;
import com.bingo.servidor.bd.ConexionSQLite;
import com.bingo.servidor.bd.UsuarioDAO;
import com.bingo.servidor.logica.GeneradorCartones;
import com.bingo.servidor.logica.GestorPartida;
import com.bingo.servidor.logica.ValidadorBingo;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import java.nio.file.Path;
import java.util.HashSet;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.*;

class LogicaYBaseDatosTest {

    @TempDir
    Path tempDir;

    private UsuarioDAO usuarioDAO;

    @BeforeEach
    void prepararBD() {
        Path dbFile = tempDir.resolve("test_bingo.db");
        ConexionSQLite.setUrlBd("jdbc:sqlite:" + dbFile.toAbsolutePath());
        ConexionSQLite.inicializarBD();
        usuarioDAO = new UsuarioDAO();
    }

    @Test
    void crudLoginCobroYAcreditacionSQLite() {
        Usuario u = new Usuario("u1", "Ana", "04141234567", 50.0, false);
        assertTrue(usuarioDAO.registrarUsuario(u, "secreta"));
        assertFalse(usuarioDAO.registrarUsuario(u, "secreta")); // ID duplicado

        assertNull(usuarioDAO.validarLogin("u1", "incorrecta"));
        Usuario autenticado = usuarioDAO.validarLogin("u1", "secreta");
        assertNotNull(autenticado);
        assertEquals("Ana", autenticado.getNombre());
        assertEquals(50.0, autenticado.getSaldo(), 0.001);

        assertTrue(usuarioDAO.cobrarCartones("u1", 30.0));
        assertFalse(usuarioDAO.cobrarCartones("u1", 30.0)); // Saldo restante 20 < 30
        assertEquals(20.0, usuarioDAO.obtenerPorId("u1").getSaldo(), 0.001);

        assertTrue(usuarioDAO.acreditarPremio("u1", 100.0));
        assertEquals(120.0, usuarioDAO.obtenerPorId("u1").getSaldo(), 0.001);
    }

    @Test
    void generadorCartonesCumpleRangosYSinRepetidos() {
        Carton carton = GeneradorCartones.generarCarton();
        assertNotNull(carton.getSerial());
        assertEquals(8, carton.getSerial().length());

        int[][] nums = carton.getNumeros();
        assertEquals(0, nums[2][2]); // Espacio libre central
        assertTrue(carton.getMarcados()[2][2]);

        Set<Integer> vistos = new HashSet<>();
        for (int col = 0; col < 5; col++) {
            int min = col * 15 + 1;
            int max = min + 14;
            for (int fila = 0; fila < 5; fila++) {
                if (fila == 2 && col == 2) continue;
                int valor = nums[fila][col];
                assertTrue(valor >= min && valor <= max, "Número fuera de rango en col " + col + ": " + valor);
                assertTrue(vistos.add(valor), "Número repetido en el cartón: " + valor);
            }
        }
    }

    @Test
    void gestorPartidaExtrae75BolitasUnicas() {
        GestorPartida gestor = new GestorPartida();
        gestor.iniciarPartida(TipoJuego.LINEA_HORIZONTAL);

        Set<Integer> bolitas = new HashSet<>();
        for (int i = 0; i < 75; i++) {
            int b = gestor.sacarSiguienteBolita();
            assertTrue(b >= 1 && b <= 75);
            assertTrue(bolitas.add(b));
        }
        assertEquals(75, bolitas.size());
        assertEquals(-1, gestor.sacarSiguienteBolita());
    }

    @Test
    void validadorBingoVerificaTodasLasModalidades() {
        int[][] matriz = {
                {1, 16, 31, 46, 61},
                {2, 17, 32, 47, 62},
                {3, 18, 0,  48, 63},
                {4, 19, 34, 49, 64},
                {5, 20, 35, 50, 65}
        };
        Carton carton = new Carton("TEST1234", matriz);

        assertTrue(ValidadorBingo.esGanador(carton, Set.of(1, 16, 31, 46, 61), TipoJuego.LINEA_HORIZONTAL));
        assertFalse(ValidadorBingo.esGanador(carton, Set.of(1, 16, 31, 46), TipoJuego.LINEA_HORIZONTAL));

        assertTrue(ValidadorBingo.esGanador(carton, Set.of(31, 32, 34, 35), TipoJuego.LINEA_VERTICAL));
        assertTrue(ValidadorBingo.esGanador(carton, Set.of(1, 17, 49, 65), TipoJuego.DIAGONAL));
        assertTrue(ValidadorBingo.esGanador(carton, Set.of(1, 61, 5, 65), TipoJuego.CUATRO_ESQUINAS));

        Set<Integer> todas = new HashSet<>();
        for (int f = 0; f < 5; f++) {
            for (int c = 0; c < 5; c++) {
                if (matriz[f][c] != 0) todas.add(matriz[f][c]);
            }
        }
        assertTrue(ValidadorBingo.esGanador(carton, todas, TipoJuego.CARTON_LLENO));
    }

    @Test
    void validadorCartonCalculaFaltantesYDaoAjustaEliminaYActualizaPassword() {
        int[][] matriz = {
                {1, 16, 31, 46, 61},
                {2, 17, 32, 47, 62},
                {3, 18, 0,  48, 63},
                {4, 19, 34, 49, 64},
                {5, 20, 35, 50, 65}
        };
        Carton carton = new Carton("FALT1234", matriz);

        assertEquals(4, ValidadorCarton.faltantesParaGanar(carton, Set.of(), TipoJuego.CUATRO_ESQUINAS));
        assertEquals(1, ValidadorCarton.faltantesParaGanar(carton, Set.of(1, 61, 5), TipoJuego.CUATRO_ESQUINAS));
        assertEquals(0, ValidadorCarton.faltantesParaGanar(carton, Set.of(1, 61, 5, 65), TipoJuego.CUATRO_ESQUINAS));
        assertEquals(1, ValidadorCarton.faltantesParaGanar(carton, Set.of(3, 18, 48), TipoJuego.LINEA_HORIZONTAL));

        // DAO: ajustarSaldo, actualizarPassword, eliminarUsuario
        Usuario u = new Usuario("u2", "Carlos", "0412", 40.0, false);
        assertTrue(usuarioDAO.registrarUsuario(u, "vieja"));
        assertTrue(usuarioDAO.ajustarSaldo("u2", 25.0));
        assertEquals(65.0, usuarioDAO.obtenerPorId("u2").getSaldo(), 0.001);
        assertTrue(usuarioDAO.ajustarSaldo("u2", -65.0));
        assertEquals(0.0, usuarioDAO.obtenerPorId("u2").getSaldo(), 0.001);
        assertFalse(usuarioDAO.ajustarSaldo("u2", -1.0)); // No permite saldo negativo

        assertTrue(usuarioDAO.actualizarPassword("u2", "nueva123"));
        assertNull(usuarioDAO.validarLogin("u2", "vieja"));
        assertNotNull(usuarioDAO.validarLogin("u2", "nueva123"));

        assertTrue(usuarioDAO.eliminarUsuario("u2"));
        assertNull(usuarioDAO.obtenerPorId("u2"));
    }
}
