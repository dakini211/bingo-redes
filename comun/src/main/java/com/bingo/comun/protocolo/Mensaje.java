package com.bingo.comun.protocolo;

import com.google.gson.Gson;
import java.lang.reflect.Type;

public class Mensaje {
    private static final Gson GSON = new Gson();

    private TipoMensaje tipo;
    private String payload; // Objeto interno convertido a JSON

    public Mensaje() {}

    private Mensaje(TipoMensaje tipo, String payload) {
        this.tipo = tipo;
        this.payload = payload;
    }

    public static Mensaje crear(TipoMensaje tipo, Object datos) {
        return new Mensaje(tipo, datos == null ? null : GSON.toJson(datos));
    }

    public static Mensaje crear(TipoMensaje tipo) {
        return new Mensaje(tipo, null);
    }

    public String aJson() {
        return GSON.toJson(this);
    }

    public static Mensaje desdeJson(String json) {
        return GSON.fromJson(json, Mensaje.class);
    }

    public <T> T obtenerDatos(Class<T> clase) {
        return payload == null ? null : GSON.fromJson(payload, clase);
    }

    public <T> T obtenerDatos(Type tipoLista) {
        return payload == null ? null : GSON.fromJson(payload, tipoLista);
    }

    public TipoMensaje getTipo() { return tipo; }
    public String getPayload() { return payload; }
}