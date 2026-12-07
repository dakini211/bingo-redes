package com.bingo.cliente.red;

import com.bingo.comun.protocolo.Mensaje;
import com.bingo.comun.protocolo.TipoMensaje;
import com.bingo.comun.seguridad.EncriptadorAES;
import com.google.gson.JsonObject;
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
                    Mensaje msg = Mensaje.desdeJson(linea);
                    if (this.alRecibirMensaje != null) {
                        Platform.runLater(() -> this.alRecibirMensaje.accept(msg));
                    }
                }
            } catch (IOException e) {
                System.out.println("Desconectado del servidor.");
            }
        }, "Hilo-ClienteTCP");
        hiloEscucha.setDaemon(true);
        hiloEscucha.start();
    }

    public void enviarLogin(String id, String password) throws Exception {
        JsonObject credenciales = new JsonObject();
        credenciales.addProperty("id", EncriptadorAES.encriptar(id));
        credenciales.addProperty("password", EncriptadorAES.encriptar(password));
        enviar(Mensaje.crear(TipoMensaje.LOGIN, credenciales));
    }

    public void enviar(Mensaje mensaje) {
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