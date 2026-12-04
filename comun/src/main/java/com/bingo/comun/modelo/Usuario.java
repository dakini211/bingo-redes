package com.bingo.comun.modelo;

public class Usuario {
    private String id;
    private String nombre;
    private String telefono;
    private double saldo;
    private boolean esAdmin;

    public Usuario() {}

    public Usuario(String id, String nombre, String telefono, double saldo, boolean esAdmin) {
        this.id = id;
        this.nombre = nombre;
        this.telefono = telefono;
        this.saldo = saldo;
        this.esAdmin = esAdmin;
    }

    public String getId() { return id; }
    public void setId(String id) { this.id = id; }

    public String getNombre() { return nombre; }
    public void setNombre(String nombre) { this.nombre = nombre; }

    public String getTelefono() { return telefono; }
    public void setTelefono(String telefono) { this.telefono = telefono; }

    public double getSaldo() { return saldo; }
    public void setSaldo(double saldo) { this.saldo = saldo; }

    public boolean isEsAdmin() { return esAdmin; }
    public void setEsAdmin(boolean esAdmin) { this.esAdmin = esAdmin; }
}
