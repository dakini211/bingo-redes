package com.bingo.comun.modelo;

public enum TipoJuego {
    LINEA_HORIZONTAL("Línea Horizontal (cualquier fila)"),
    LINEA_VERTICAL("Línea Vertical (cualquier columna)"),
    DIAGONAL("Diagonal"),
    CUATRO_ESQUINAS("Cuatro Esquinas"),
    CARTON_LLENO("Cartón Lleno");

    private final String descripcion;

    TipoJuego(String descripcion) {
        this.descripcion = descripcion;
    }

    public String getDescripcion() {
        return descripcion;
    }
}