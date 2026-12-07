package com.bingo.servidor.red;

import com.bingo.comun.modelo.Usuario;
import com.bingo.comun.protocolo.Mensaje;
import com.bingo.comun.protocolo.TipoMensaje;
import com.bingo.comun.seguridad.EncriptadorAES;
import com.google.gson.JsonObject;

import java.io.*;
import java.net.Socket;
import java.nio.charset.StandardCharsets;

public class ManejadorCliente implements Runnable {
    private final Socket socket;
    private final ServidorTCP servidor;
    private PrintWriter salida;
    private BufferedReader entrada;
    private Usuario usuarioAutenticado;

    public ManejadorCliente(Socket socket, ServidorTCP servidor) {
        this.socket = socket;
        this.servidor = servidor;
    }

    @Override
    public void run() {
        try {
            entrada = new BufferedReader(new InputStreamReader(socket.getInputStream(), StandardCharsets.UTF_8));
            salida = new PrintWriter(new OutputStreamWriter(socket.getOutputStream(), StandardCharsets.UTF_8), true);

            String linea;
            while ((linea = entrada.readLine()) != null) {
                Mensaje mensaje = Mensaje.desdeJson(linea);
                procesarMensaje(mensaje);
            }
        } catch (IOException e) {
            System.out.println("Cliente desconectado: " + socket.getInetAddress());
        } finally {
            servidor.removerCliente(this);
            cerrar();
        }
    }

    private void procesarMensaje(Mensaje mensaje) {
        try {
            switch (mensaje.getTipo()) {
                case LOGIN -> {
                    JsonObject datos = mensaje.obtenerDatos(JsonObject.class);
                    String idPlano = EncriptadorAES.desencriptar(datos.get("id").getAsString());
                    String passPlano = EncriptadorAES.desencriptar(datos.get("password").getAsString());

                    // TODO: Reemplazar con consulta real a UsuarioDAO (Integrante 2)
                    if (!idPlano.isBlank() && !passPlano.isBlank()) {
                        this.usuarioAutenticado = new Usuario(idPlano, "Jugador " + idPlano, "0000", 100.0, false);
                        enviar(Mensaje.crear(TipoMensaje.LOGIN_OK, usuarioAutenticado));
                    } else {
                        enviar(Mensaje.crear(TipoMensaje.LOGIN_ERROR, "Credenciales inválidas"));
                    }
                }
                case COMPRAR_CARTONES, CANTAR_BINGO -> {
                    // Aquí se conectará GestorPartida / ValidadorBingo del Integrante 2
                    System.out.println("Evento recibido de " + idActual() + ": " + mensaje.getTipo());
                }
                default -> enviar(Mensaje.crear(TipoMensaje.ERROR, "Tipo de mensaje no soportado"));
            }
        } catch (Exception e) {
            enviar(Mensaje.crear(TipoMensaje.ERROR, "Error procesando solicitud: " + e.getMessage()));
        }
    }

    public void enviar(Mensaje mensaje) {
        if (salida != null) {
            salida.println(mensaje.aJson());
        }
    }

    private String idActual() {
        return usuarioAutenticado != null ? usuarioAutenticado.getId() : "Anónimo";
    }

    public void cerrar() {
        try {
            if (socket != null && !socket.isClosed()) socket.close();
        } catch (IOException ignored) {}
    }
}
