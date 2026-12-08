package com.bingo.cliente.red;

import com.bingo.comun.protocolo.Mensaje;
import com.bingo.comun.protocolo.TipoMensaje;
import com.bingo.comun.seguridad.EncriptadorAES;
import com.google.gson.JsonObject;
import com.google.gson.JsonSyntaxException;
import javafx.application.Platform;

import java.io.*;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.util.function.Consumer;

public class ClienteTCP {
    private Socket socket;
    private PrintWriter salida;
    private BufferedReader entrada;
    private Consumer<Mensaje> alRecibirMensaje;

    public void conectar(String ip, int puerto, Consumer<Mensaje> alRecibirMensaje) throws IOException {
        this.alRecibirMensaje = alRecibirMensaje;
        this.socket = new Socket(ip, puerto);
        this.salida = new PrintWriter(new OutputStreamWriter(socket.getOutputStream(), StandardCharsets.UTF_8), true);
        this.entrada = new BufferedReader(new InputStreamReader(socket.getInputStream(), StandardCharsets.UTF_8));

        Thread hiloEscucha = new Thread(() -> {
            try {
                String linea;
                while ((linea = entrada.readLine()) != null) {
                    try {
                        Mensaje msg = Mensaje.desdeJson(linea);
                        if (msg != null && this.alRecibirMensaje != null) {
                            entregarMensaje(msg);
                        }
                    } catch (JsonSyntaxException e) {
                        System.err.println("Mensaje inválido recibido del servidor: " + e.getMessage());
                    }
                }
            } catch (IOException e) {
                System.out.println("Desconectado del servidor.");
            }
        }, "Hilo-ClienteTCP");
        hiloEscucha.setDaemon(true);
        hiloEscucha.start();
    }

    private void entregarMensaje(Mensaje msg) {
        try {
            Platform.runLater(() -> this.alRecibirMensaje.accept(msg));
        } catch (IllegalStateException toolkitNoIniciado) {
            this.alRecibirMensaje.accept(msg);
        }
    }

    public void enviarLogin(String id, String password) throws Exception {
        JsonObject credenciales = new JsonObject();
        credenciales.addProperty("id", EncriptadorAES.encriptar(id));
        credenciales.addProperty("password", EncriptadorAES.encriptar(password));
        enviar(Mensaje.crear(TipoMensaje.LOGIN, credenciales));
    }

    public void enviarCompraCartones(int cantidad) {
        JsonObject datos = new JsonObject();
        datos.addProperty("cantidad", cantidad);
        enviar(Mensaje.crear(TipoMensaje.COMPRAR_CARTONES, datos));
    }

    public void enviarCantarBingo(String serial) {
        JsonObject datos = new JsonObject();
        datos.addProperty("serial", serial);
        enviar(Mensaje.crear(TipoMensaje.CANTAR_BINGO, datos));
    }

    public boolean isConectado() {
        return socket != null && socket.isConnected() && !socket.isClosed();
    }

    public synchronized void enviar(Mensaje mensaje) {
        if (salida != null) {
            salida.println(mensaje.aJson());
        }
    }

    public void desconectar() {
        try {
            if (socket != null && !socket.isClosed()) socket.close();
        } catch (IOException ignored) {}
    }
}