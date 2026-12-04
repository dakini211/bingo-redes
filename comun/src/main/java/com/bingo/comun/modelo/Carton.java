package com.bingo.comun.modelo;

public class Carton {
    private String serial;
    private int[][] numeros;      // Matriz 5x5 (centro [2][2] = 0 es espacio libre)
    private boolean[][] marcados; // Casillas marcadas por el jugador o el auto-marcado

    public Carton() {}

    public Carton(String serial, int[][] numeros) {
        this.serial = serial;
        this.numeros = numeros;
        this.marcados = new boolean[5][5];
        this.marcados[2][2] = true; // El centro siempre inicia marcado
    }

    public String getSerial() { return serial; }
    public void setSerial(String serial) { this.serial = serial; }

    public int[][] getNumeros() { return numeros; }
    public void setNumeros(int[][] numeros) { this.numeros = numeros; }

    public boolean[][] getMarcados() { return marcados; }
    public void setMarcados(boolean[][] marcados) { this.marcados = marcados; }
}