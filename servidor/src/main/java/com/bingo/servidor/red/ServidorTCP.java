package com.bingo.servidor.red;

import com.bingo.comun.modelo.Carton;
import com.bingo.comun.modelo.TipoJuego;
import com.bingo.comun.modelo.Usuario;
import com.bingo.comun.protocolo.Mensaje;
import com.bingo.comun.protocolo.TipoMensaje;
import com.bingo.servidor.bd.UsuarioDAO;
import com.bingo.servidor.logica.GeneradorCartones;
import com.bingo.servidor.logica.GestorPartida;
import com.bingo.servidor.logica.ValidadorBingo;
import com.google.gson.JsonObject;

import java.io.IOException;
import java.net.ServerSocket;
import java.net.Socket;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class ServidorTCP {
    private static final int MAX_CARTONES_POR_JUGADOR = 4;

    private final int puerto;
    private final List<ManejadorCliente> clientes = new CopyOnWriteArrayList<>();
    private final ExecutorService poolHilos = Executors.newCachedThreadPool();
    private final UsuarioDAO usuarioDAO;
    private final GestorPartida gestorPartida;
    private ServerSocket serverSocket;
    private volatile boolean activo;

    public ServidorTCP(int puerto) {
        this(puerto, new UsuarioDAO(), new GestorPartida());
    }

    public ServidorTCP(int puerto, UsuarioDAO usuarioDAO, GestorPartida gestorPartida) {
        this.puerto = puerto;
        this.usuarioDAO = usuarioDAO;
        this.gestorPartida = gestorPartida;
    }

    public void iniciar() {
        try {
            this.serverSocket = new ServerSocket(puerto);
            this.activo = true;
            System.out.println("Servidor Bingo TCP escuchando en puerto " + getPuertoLocal());
            Thread hiloAceptacion = new Thread(() -> {
                try {
                    while (activo) {
                        Socket socketCliente = serverSocket.accept();
                        ManejadorCliente manejador = new ManejadorCliente(socketCliente, this);
                        clientes.add(manejador);
                        poolHilos.execute(manejador);
                    }
                } catch (IOException e) {
                    if (activo) System.err.println("Error en ServidorTCP: " + e.getMessage());
                }
            }, "Hilo-ServidorTCP");
            hiloAceptacion.setDaemon(true);
            hiloAceptacion.start();
        } catch (IOException e) {
            System.err.println("No se pudo iniciar ServidorTCP en puerto " + puerto + ": " + e.getMessage());
        }
    }

    /**
     * Crea el usuario administrador por defecto si la tabla de usuarios está vacía.
     */
    public void inicializarUsuariosPorDefecto() {
        if (usuarioDAO.listarUsuarios().isEmpty()) {
            usuarioDAO.registrarUsuario(new Usuario("admin", "Administrador", "0414-0000000", 0.0, true), "admin123");
        }
    }

    /**
     * Crea jugadores (jugador01..jugador0N) según la cantidad de clientes TCP conectados.
     *
     * @return cantidad de jugadores nuevos creados.
     */
    public int inicializarJugadoresSegunConectados() {
        int conectados = getCantidadClientesConectados();
        int creados = 0;

        for (int i = 1; i <= conectados; i++) {
            String id = String.format("jugador%02d", i);
            if (usuarioDAO.obtenerPorId(id) == null) {
                Usuario nuevo = new Usuario(id, "Jugador " + i, "0414-000000" + i, 100.0, false);
                usuarioDAO.registrarUsuario(nuevo, "clave123");
                creados++;
            }
        }
        return creados;
    }

    public synchronized void autenticarUsuario(ManejadorCliente cliente, String id, String passwordPlano) {
        if (cliente.getUsuarioAutenticado() != null) {
            cliente.enviar(Mensaje.crear(TipoMensaje.LOGIN_ERROR, "Este cliente ya inició sesión"));
            return;
        }
        if (id == null || id.isBlank() || passwordPlano == null || passwordPlano.isBlank()) {
            cliente.enviar(Mensaje.crear(TipoMensaje.LOGIN_ERROR, "Credenciales inválidas"));
            return;
        }

        Usuario usuario = usuarioDAO.validarLogin(id, passwordPlano);
        if (usuario == null) {
            cliente.enviar(Mensaje.crear(TipoMensaje.LOGIN_ERROR, "Usuario o contraseña incorrectos"));
            return;
        }

        for (ManejadorCliente otro : clientes) {
            Usuario otroUsuario = otro.getUsuarioAutenticado();
            if (otro != cliente && otroUsuario != null && otroUsuario.getId().equals(id)) {
                cliente.enviar(Mensaje.crear(TipoMensaje.LOGIN_ERROR, "La sesión ya está activa en otro cliente"));
                return;
            }
        }

        cliente.setUsuarioAutenticado(usuario);
        cliente.enviar(Mensaje.crear(TipoMensaje.LOGIN_OK, usuario));
    }

    public synchronized void procesarCompraCartones(ManejadorCliente cliente, int cantidad) {
        Usuario usuario = cliente.getUsuarioAutenticado();
        if (usuario == null) {
            cliente.enviar(Mensaje.crear(TipoMensaje.ERROR, "Debe iniciar sesión antes de comprar cartones"));
            return;
        }
        if (gestorPartida.isPartidaEnCurso()) {
            cliente.enviar(Mensaje.crear(TipoMensaje.ERROR, "La partida ya inició; las compras están cerradas"));
            return;
        }
        if (cantidad < 1 || cantidad > MAX_CARTONES_POR_JUGADOR) {
            cliente.enviar(Mensaje.crear(TipoMensaje.ERROR, "Cantidad inválida: debe comprar entre 1 y " + MAX_CARTONES_POR_JUGADOR + " cartones"));
            return;
        }

        int actuales = gestorPartida.contarCartonesUsuario(usuario.getId());
        if (actuales + cantidad > MAX_CARTONES_POR_JUGADOR) {
            cliente.enviar(Mensaje.crear(TipoMensaje.ERROR, "Límite máximo de " + MAX_CARTONES_POR_JUGADOR + " cartones por jugador alcanzado"));
            return;
        }

        double costoTotal = cantidad * gestorPartida.getPrecioCarton();
        if (!usuarioDAO.cobrarCartones(usuario.getId(), costoTotal)) {
            cliente.enviar(Mensaje.crear(TipoMensaje.ERROR, "Saldo insuficiente para comprar " + cantidad + " cartón(es)"));
            return;
        }

        List<Carton> nuevosCartones = new ArrayList<>(cantidad);
        for (int i = 0; i < cantidad; i++) {
            Carton carton = GeneradorCartones.generarCarton();
            gestorPartida.registrarCarton(usuario.getId(), carton);
            nuevosCartones.add(carton);
        }

        Usuario actualizado = usuarioDAO.obtenerPorId(usuario.getId());
        if (actualizado != null) {
            cliente.setUsuarioAutenticado(actualizado);
            cliente.enviar(Mensaje.crear(TipoMensaje.CARTONES_ASIGNADOS, nuevosCartones));
            cliente.enviar(Mensaje.crear(TipoMensaje.ACTUALIZAR_SALDO, actualizado.getSaldo()));
        } else {
            cliente.enviar(Mensaje.crear(TipoMensaje.CARTONES_ASIGNADOS, nuevosCartones));
        }
    }

    public synchronized void procesarCantoBingo(ManejadorCliente cliente, String serial) {
        Usuario usuario = cliente.getUsuarioAutenticado();
        if (usuario == null) {
            cliente.enviar(Mensaje.crear(TipoMensaje.ERROR, "Debe iniciar sesión antes de cantar bingo"));
            return;
        }
        if (!gestorPartida.isPartidaEnCurso()) {
            cliente.enviar(Mensaje.crear(TipoMensaje.BINGO_INVALIDO, "No hay ninguna partida en curso"));
            return;
        }
        if (serial == null || serial.isBlank()) {
            cliente.enviar(Mensaje.crear(TipoMensaje.BINGO_INVALIDO, "Serial de cartón inválido"));
            return;
        }

        Carton carton = gestorPartida.obtenerCartonPorSerial(serial);
        if (carton == null) {
            cliente.enviar(Mensaje.crear(TipoMensaje.BINGO_INVALIDO, "Cartón no encontrado: " + serial));
            return;
        }

        String dueno = gestorPartida.obtenerDuenoCarton(serial);
        if (!usuario.getId().equals(dueno)) {
            cliente.enviar(Mensaje.crear(TipoMensaje.BINGO_INVALIDO, "El cartón " + serial + " no pertenece al jugador"));
            return;
        }

        boolean esValido = ValidadorBingo.esGanador(
                carton,
                gestorPartida.getHistorialBolitas(),
                gestorPartida.getModalidadActiva()
        );

        if (!esValido) {
            cliente.enviar(Mensaje.crear(TipoMensaje.BINGO_INVALIDO,
                    "El cartón " + serial + " no cumple la modalidad " + gestorPartida.getModalidadActiva().name()));
            return;
        }

        double premio = gestorPartida.getPozoAcumulado();
        gestorPartida.finalizarPartida();

        if (premio > 0) {
            usuarioDAO.acreditarPremio(usuario.getId(), premio);
        }

        Usuario ganador = usuarioDAO.obtenerPorId(usuario.getId());
        if (ganador != null) {
            cliente.setUsuarioAutenticado(ganador);
            cliente.enviar(Mensaje.crear(TipoMensaje.ACTUALIZAR_SALDO, ganador.getSaldo()));
        }

        JsonObject infoGanador = new JsonObject();
        infoGanador.addProperty("id", usuario.getId());
        infoGanador.addProperty("nombre", usuario.getNombre());
        infoGanador.addProperty("serial", serial);
        infoGanador.addProperty("premio", premio);
        infoGanador.addProperty("modalidad", gestorPartida.getModalidadActiva().name());
        broadcast(Mensaje.crear(TipoMensaje.GANADOR, infoGanador));
    }

    public synchronized void iniciarPartida(TipoJuego modalidad) {
        if (modalidad == null) {
            throw new IllegalArgumentException("La modalidad no puede ser nula");
        }
        gestorPartida.iniciarPartida(modalidad);
        JsonObject datos = new JsonObject();
        datos.addProperty("modalidad", modalidad.name());
        broadcast(Mensaje.crear(TipoMensaje.INICIO_JUEGO, datos));
    }

    public synchronized int sacarYEnviarBolita() {
        int numero = gestorPartida.sacarSiguienteBolita();
        if (numero != -1) {
            JsonObject datos = new JsonObject();
            datos.addProperty("turno", gestorPartida.getHistorialOrdenado().size());
            datos.addProperty("numero", numero);
            broadcast(Mensaje.crear(TipoMensaje.BOLITA, datos));
        }
        return numero;
    }

    public void broadcast(Mensaje mensaje) {
        for (ManejadorCliente cliente : clientes) {
            cliente.enviar(mensaje);
        }
    }

    public void removerCliente(ManejadorCliente cliente) {
        clientes.remove(cliente);
    }

    public int getPuertoLocal() {
        return serverSocket != null ? serverSocket.getLocalPort() : puerto;
    }

    public UsuarioDAO getUsuarioDAO() {
        return usuarioDAO;
    }

    public GestorPartida getGestorPartida() {
        return gestorPartida;
    }

    public int getCantidadClientesConectados() {
        return clientes.size();
    }

    public void detener() {
        activo = false;
        clientes.forEach(ManejadorCliente::cerrar);
        poolHilos.shutdownNow();
        try {
            if (serverSocket != null) serverSocket.close();
        } catch (IOException ignored) {}
    }
}
