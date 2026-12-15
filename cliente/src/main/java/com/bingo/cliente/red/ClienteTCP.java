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
    private volatile Socket socket;
    private PrintWriter salida;
    private BufferedReader entrada;
    private Consumer<Mensaje> alRecibirMensaje;
    private volatile Runnable alDesconectar;

    public void setAlDesconectar(Runnable alDesconectar) {
        this.alDesconectar = alDesconectar;
    }

    public synchronized void conectar(String ip, int puerto, Consumer<Mensaje> alRecibirMensaje) throws IOException {
        cerrarSocketActualSinNotificar();

        this.alRecibirMensaje = alRecibirMensaje;
        Socket nuevoSocket = new Socket(ip, puerto);
        this.socket = nuevoSocket;
        this.salida = new PrintWriter(new OutputStreamWriter(nuevoSocket.getOutputStream(), StandardCharsets.UTF_8), true);
        this.entrada = new BufferedReader(new InputStreamReader(nuevoSocket.getInputStream(), StandardCharsets.UTF_8));

        BufferedReader lectorLocal = this.entrada;
        Thread hiloEscucha = new Thread(() -> {
            try {
                String linea;
                while ((linea = lectorLocal.readLine()) != null) {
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
            } finally {
                manejarFinDeConexion(nuevoSocket);
            }
        }, "Hilo-ClienteTCP");
        hiloEscucha.setDaemon(true);
        hiloEscucha.start();
    }

    private void manejarFinDeConexion(Socket socketFinalizado) {
        boolean eraActivo;
        synchronized (this) {
            eraActivo = (this.socket == socketFinalizado);
            if (eraActivo) {
                this.socket = null;
                this.salida = null;
                this.entrada = null;
            }
        }
        try {
            if (!socketFinalizado.isClosed()) {
                socketFinalizado.close();
            }
        } catch (IOException ignored) {}

        if (eraActivo) {
            notificarDesconexion();
        }
    }

    private void cerrarSocketActualSinNotificar() {
        Socket anterior = this.socket;
        this.socket = null;
        this.salida = null;
        this.entrada = null;
        if (anterior != null && !anterior.isClosed()) {
            try {
                anterior.close();
            } catch (IOException ignored) {}
        }
    }

    private void entregarMensaje(Mensaje msg) {
        try {
            Platform.runLater(() -> this.alRecibirMensaje.accept(msg));
        } catch (IllegalStateException toolkitNoIniciado) {
            this.alRecibirMensaje.accept(msg);
        }
    }

    private void notificarDesconexion() {
        Runnable cb = this.alDesconectar;
        if (cb == null) return;
        try {
            Platform.runLater(cb);
        } catch (IllegalStateException toolkitNoIniciado) {
            cb.run();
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
        Socket s = this.socket;
        return s != null && s.isConnected() && !s.isClosed();
    }

    public synchronized void enviar(Mensaje mensaje) {
        if (salida != null) {
            salida.println(mensaje.aJson());
        }
    }

    public synchronized void desconectar() {
        cerrarSocketActualSinNotificar();
    }
}
