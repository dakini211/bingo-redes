package com.bingo.servidor.red;

import com.bingo.comun.modelo.Usuario;
import com.bingo.comun.protocolo.Mensaje;
import com.bingo.comun.protocolo.TipoMensaje;
import com.bingo.comun.seguridad.EncriptadorAES;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.google.gson.JsonSyntaxException;

import java.io.*;
import java.net.Socket;
import java.nio.charset.StandardCharsets;

public class ManejadorCliente implements Runnable {
    private final Socket socket;
    private final ServidorTCP servidor;
    private final PrintWriter salida;
    private final BufferedReader entrada;
    private volatile Usuario usuarioAutenticado;

    public ManejadorCliente(Socket socket, ServidorTCP servidor) throws IOException {
        this.socket = socket;
        this.servidor = servidor;
        this.salida = new PrintWriter(new OutputStreamWriter(socket.getOutputStream(), StandardCharsets.UTF_8), true);
        this.entrada = new BufferedReader(new InputStreamReader(socket.getInputStream(), StandardCharsets.UTF_8));
    }

    @Override
    public void run() {
        try {
            String linea;
            while ((linea = entrada.readLine()) != null) {
                try {
                    Mensaje mensaje = Mensaje.desdeJson(linea);
                    procesarMensaje(mensaje);
                } catch (JsonSyntaxException e) {
                    enviar(Mensaje.crear(TipoMensaje.ERROR, "JSON inválido"));
                }
            }
        } catch (IOException e) {
            System.out.println("Cliente desconectado: " + socket.getInetAddress());
        } finally {
            servidor.removerCliente(this);
            cerrar();
        }
    }

    private void procesarMensaje(Mensaje mensaje) {
        if (mensaje == null || mensaje.getTipo() == null) {
            enviar(Mensaje.crear(TipoMensaje.ERROR, "Mensaje malformado"));
            return;
        }
        try {
            switch (mensaje.getTipo()) {
                case LOGIN -> {
                    JsonObject datos = mensaje.obtenerDatos(JsonObject.class);
                    if (datos == null
                            || !datos.has("id") || datos.get("id").isJsonNull()
                            || !datos.has("password") || datos.get("password").isJsonNull()) {
                        enviar(Mensaje.crear(TipoMensaje.LOGIN_ERROR, "Faltan credenciales"));
                        return;
                    }
                    String idPlano = EncriptadorAES.desencriptar(datos.get("id").getAsString());
                    String passPlano = EncriptadorAES.desencriptar(datos.get("password").getAsString());
                    servidor.autenticarUsuario(this, idPlano, passPlano);
                }
                case COMPRAR_CARTONES -> {
                    int cantidad = extraerCantidad(mensaje);
                    servidor.procesarCompraCartones(this, cantidad);
                }
                case CANTAR_BINGO -> {
                    String serial = extraerSerial(mensaje);
                    servidor.procesarCantoBingo(this, serial);
                }
                default -> enviar(Mensaje.crear(TipoMensaje.ERROR, "Tipo de mensaje no soportado"));
            }
        } catch (Exception e) {
            enviar(Mensaje.crear(TipoMensaje.ERROR, "Error procesando solicitud: " + e.getMessage()));
        }
    }

    private int extraerCantidad(Mensaje mensaje) {
        if (mensaje.getPayload() == null) return -1;
        JsonElement el = JsonParser.parseString(mensaje.getPayload());
        if (el.isJsonObject() && el.getAsJsonObject().has("cantidad")) {
            return el.getAsJsonObject().get("cantidad").getAsInt();
        }
        if (el.isJsonPrimitive() && el.getAsJsonPrimitive().isNumber()) {
            return el.getAsInt();
        }
        return -1;
    }

    private String extraerSerial(Mensaje mensaje) {
        if (mensaje.getPayload() == null) return null;
        JsonElement el = JsonParser.parseString(mensaje.getPayload());
        if (el.isJsonObject() && el.getAsJsonObject().has("serial")) {
            return el.getAsJsonObject().get("serial").getAsString();
        }
        if (el.isJsonPrimitive() && el.getAsJsonPrimitive().isString()) {
            return el.getAsString();
        }
        return null;
    }

    public String getDireccionRemota() {
        return socket != null && socket.getInetAddress() != null
                ? socket.getInetAddress().getHostAddress()
                : "desconocida";
    }

    public Usuario getUsuarioAutenticado() {
        return usuarioAutenticado;
    }

    public void setUsuarioAutenticado(Usuario usuarioAutenticado) {
        this.usuarioAutenticado = usuarioAutenticado;
    }

    public synchronized void enviar(Mensaje mensaje) {
        if (salida != null && !socket.isClosed()) {
            salida.println(mensaje.aJson());
        }
    }

    public void cerrar() {
        try {
            if (socket != null && !socket.isClosed()) socket.close();
        } catch (IOException ignored) {}
    }
}
