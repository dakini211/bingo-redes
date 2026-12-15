package com.bingo.cliente;

import com.bingo.cliente.red.ClienteTCP;
import com.bingo.comun.modelo.Carton;
import com.bingo.comun.modelo.TipoJuego;
import com.bingo.comun.modelo.Usuario;
import com.bingo.comun.protocolo.Mensaje;
import com.bingo.comun.protocolo.TipoMensaje;
import com.bingo.servidor.bd.ConexionSQLite;
import com.bingo.servidor.bd.UsuarioDAO;
import com.bingo.servidor.red.ServidorTCP;
import com.google.gson.JsonObject;
import com.google.gson.reflect.TypeToken;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import java.lang.reflect.Type;
import java.nio.file.Path;
import java.util.List;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;

import static org.junit.jupiter.api.Assertions.*;

class IntegracionRedBdTest {

    @TempDir
    Path tempDir;

    private ServidorTCP servidor;
    private UsuarioDAO usuarioDAO;
    private int puerto;

    @BeforeEach
    void iniciarServidor() {
        Path dbFile = tempDir.resolve("integracion_bingo.db");
        ConexionSQLite.setUrlBd("jdbc:sqlite:" + dbFile.toAbsolutePath());
        ConexionSQLite.inicializarBD();

        servidor = new ServidorTCP(0);
        servidor.inicializarUsuariosPorDefecto();
        servidor.getUsuarioDAO().registrarUsuario(new Usuario("jugador01", "Jugador 1", "0414-0000001", 100.0, false), "clave123");
        servidor.getUsuarioDAO().registrarUsuario(new Usuario("jugador02", "Jugador 2", "0414-0000002", 100.0, false), "clave123");
        servidor.iniciar();
        puerto = servidor.getPuertoLocal();
        usuarioDAO = servidor.getUsuarioDAO();
    }

    @AfterEach
    void detenerServidor() {
        if (servidor != null) {
            servidor.detener();
        }
        ConexionSQLite.cerrarConexion();
    }

    @Test
    void flujoCompletoLoginCompraPartidaBolitasYGanador() throws Exception {
        ClienteTCP cliente1 = new ClienteTCP();
        ClienteTCP cliente2 = new ClienteTCP();
        BlockingQueue<Mensaje> cola1 = new LinkedBlockingQueue<>();
        BlockingQueue<Mensaje> cola2 = new LinkedBlockingQueue<>();

        try {
            cliente1.conectar("127.0.0.1", puerto, cola1::add);
            cliente2.conectar("127.0.0.1", puerto, cola2::add);

            // 1. Login fallido por clave incorrecta
            cliente1.enviarLogin("jugador01", "clave_mala");
            Mensaje respError = esperarTipo(cola1, TipoMensaje.LOGIN_ERROR);
            assertNotNull(respError);

            // 2. Login válido con AES + SQLite
            cliente1.enviarLogin("jugador01", "clave123");
            Mensaje respOk1 = esperarTipo(cola1, TipoMensaje.LOGIN_OK);
            Usuario u1 = respOk1.obtenerDatos(Usuario.class);
            assertEquals("jugador01", u1.getId());
            assertEquals(100.0, u1.getSaldo(), 0.001);

            // 3. Sesión duplicada rechazada
            cliente2.enviarLogin("jugador01", "clave123");
            Mensaje respDuplicado = esperarTipo(cola2, TipoMensaje.LOGIN_ERROR);
            assertTrue(respDuplicado.getPayload().contains("activa"));

            // 4. Login válido del segundo jugador
            cliente2.enviarLogin("jugador02", "clave123");
            Mensaje respOk2 = esperarTipo(cola2, TipoMensaje.LOGIN_OK);
            assertEquals("jugador02", respOk2.obtenerDatos(Usuario.class).getId());

            // 5. Compra de cartones (2 para jugador01 = $20, 1 para jugador02 = $10 -> pozo $30)
            cliente1.enviarCompraCartones(2);
            Mensaje msgCartones1 = esperarTipo(cola1, TipoMensaje.CARTONES_ASIGNADOS);
            Type tipoListaCarton = new TypeToken<List<Carton>>() {}.getType();
            List<Carton> cartones1 = msgCartones1.obtenerDatos(tipoListaCarton);
            assertEquals(2, cartones1.size());

            Mensaje msgSaldo1 = esperarTipo(cola1, TipoMensaje.ACTUALIZAR_SALDO);
            assertEquals(80.0, msgSaldo1.obtenerDatos(Double.class), 0.001);
            assertEquals(80.0, usuarioDAO.obtenerPorId("jugador01").getSaldo(), 0.001);

            cliente2.enviarCompraCartones(1);
            Mensaje msgCartones2 = esperarTipo(cola2, TipoMensaje.CARTONES_ASIGNADOS);
            List<Carton> cartones2 = msgCartones2.obtenerDatos(tipoListaCarton);
            assertEquals(1, cartones2.size());
            Mensaje msgSaldo2 = esperarTipo(cola2, TipoMensaje.ACTUALIZAR_SALDO);
            assertEquals(90.0, msgSaldo2.obtenerDatos(Double.class), 0.001);

            // 6. Iniciar partida en modalidad CUATRO_ESQUINAS
            servidor.iniciarPartida(TipoJuego.CUATRO_ESQUINAS);
            Mensaje inicio1 = esperarTipo(cola1, TipoMensaje.INICIO_JUEGO);
            Mensaje inicio2 = esperarTipo(cola2, TipoMensaje.INICIO_JUEGO);
            assertEquals("CUATRO_ESQUINAS", inicio1.obtenerDatos(JsonObject.class).get("modalidad").getAsString());
            assertEquals("CUATRO_ESQUINAS", inicio2.obtenerDatos(JsonObject.class).get("modalidad").getAsString());

            // 7. Compra rechazada mientras la partida está en curso
            cliente1.enviarCompraCartones(1);
            Mensaje compraCerrada = esperarTipo(cola1, TipoMensaje.ERROR);
            assertTrue(compraCerrada.getPayload().contains("cerradas"));

            // 8. Canto inválido antes de tener las 4 esquinas
            Carton cartonJugador1 = cartones1.get(0);
            cliente1.enviarCantarBingo(cartonJugador1.getSerial());
            Mensaje bingoInvalido = esperarTipo(cola1, TipoMensaje.BINGO_INVALIDO);
            assertNotNull(bingoInvalido);
            assertTrue(servidor.getGestorPartida().isPartidaEnCurso());

            // 9. Sacar bolitas hasta que salga ganador jugador01 en CUATRO_ESQUINAS
            int[][] nums = cartonJugador1.getNumeros();
            int e1 = nums[0][0], e2 = nums[0][4], e3 = nums[4][0], e4 = nums[4][4];
            while (true) {
                int bolita = servidor.sacarYEnviarBolita();
                assertNotEquals(-1, bolita);
                esperarTipo(cola1, TipoMensaje.BOLITA);
                esperarTipo(cola2, TipoMensaje.BOLITA);
                var hist = servidor.getGestorPartida().getHistorialBolitas();
                if (hist.contains(e1) && hist.contains(e2) && hist.contains(e3) && hist.contains(e4)) {
                    break;
                }
            }

            // 10. Canto válido de bingo: actualiza saldo en SQLite y difunde GANADOR a todos
            cliente1.enviarCantarBingo(cartonJugador1.getSerial());
            Mensaje saldoPremio = esperarTipo(cola1, TipoMensaje.ACTUALIZAR_SALDO);
            assertEquals(110.0, saldoPremio.obtenerDatos(Double.class), 0.001); // 80 + 30 de pozo
            assertEquals(110.0, usuarioDAO.obtenerPorId("jugador01").getSaldo(), 0.001);

            Mensaje ganador1 = esperarTipo(cola1, TipoMensaje.GANADOR);
            Mensaje ganador2 = esperarTipo(cola2, TipoMensaje.GANADOR);
            assertEquals("jugador01", ganador1.obtenerDatos(JsonObject.class).get("id").getAsString());
            assertEquals(cartonJugador1.getSerial(), ganador2.obtenerDatos(JsonObject.class).get("serial").getAsString());
            assertFalse(servidor.getGestorPartida().isPartidaEnCurso());
        } finally {
            cliente1.desconectar();
            cliente2.desconectar();
        }
    }

    @Test
    void validacionesDeLimiteSaldoYReLogin() throws Exception {
        usuarioDAO.registrarUsuario(new Usuario("pobre", "Jugador Sin Saldo", "0414", 5.0, false), "clave");
        ClienteTCP cliente = new ClienteTCP();
        BlockingQueue<Mensaje> cola = new LinkedBlockingQueue<>();

        try {
            cliente.conectar("127.0.0.1", puerto, cola::add);

            // Compra sin autenticar
            cliente.enviarCompraCartones(1);
            Mensaje sinLogin = esperarTipo(cola, TipoMensaje.ERROR);
            assertTrue(sinLogin.getPayload().contains("sesión"));

            // Login válido
            cliente.enviarLogin("pobre", "clave");
            assertEquals(TipoMensaje.LOGIN_OK, esperarTipo(cola, TipoMensaje.LOGIN_OK).getTipo());

            // Re-login en el mismo socket rechazado
            cliente.enviarLogin("jugador01", "clave123");
            Mensaje relogin = esperarTipo(cola, TipoMensaje.LOGIN_ERROR);
            assertTrue(relogin.getPayload().contains("ya inició sesión"));

            // Saldo insuficiente ($5 < $10)
            cliente.enviarCompraCartones(1);
            Mensaje sinSaldo = esperarTipo(cola, TipoMensaje.ERROR);
            assertTrue(sinSaldo.getPayload().contains("Saldo insuficiente"));

            // Cantidad fuera de rango (5 > máximo 4)
            cliente.enviarCompraCartones(5);
            Mensaje limite = esperarTipo(cola, TipoMensaje.ERROR);
            assertTrue(limite.getPayload().contains("Cantidad inválida"));
        } finally {
            cliente.desconectar();
        }
    }

    private Mensaje esperarTipo(BlockingQueue<Mensaje> cola, TipoMensaje tipoEsperado) throws InterruptedException {
        long limite = System.currentTimeMillis() + 5000;
        while (System.currentTimeMillis() < limite) {
            Mensaje msg = cola.poll(200, TimeUnit.MILLISECONDS);
            if (msg != null && msg.getTipo() == tipoEsperado) {
                return msg;
            }
        }
        fail("Tiempo agotado esperando mensaje de tipo: " + tipoEsperado);
        return null;
    }
}
