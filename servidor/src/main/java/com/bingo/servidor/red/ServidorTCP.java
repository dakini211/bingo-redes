package com.bingo.servidor.red;

import com.bingo.comun.protocolo.Mensaje;

import java.io.IOException;
import java.net.ServerSocket;
import java.net.Socket;
import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class ServidorTCP {
    private final int puerto;
    private final List<ManejadorCliente> clientes = new CopyOnWriteArrayList<>();
    private final ExecutorService poolHilos = Executors.newCachedThreadPool();
    private ServerSocket serverSocket;
    private volatile boolean activo;

    public ServidorTCP(int puerto) {
        this.puerto = puerto;
    }

    public void iniciar() {
        activo = true;
        new Thread(() -> {
            try (ServerSocket ss = new ServerSocket(puerto)) {
                this.serverSocket = ss;
                System.out.println("Servidor Bingo TCP escuchando en puerto " + puerto);
                while (activo) {
                    Socket socketCliente = ss.accept();
                    ManejadorCliente manejador = new ManejadorCliente(socketCliente, this);
                    clientes.add(manejador);
                    poolHilos.execute(manejador);
                }
            } catch (IOException e) {
                if (activo) System.err.println("Error en ServidorTCP: " + e.getMessage());
            }
        }, "Hilo-ServidorTCP").start();
    }

    public void broadcast(Mensaje mensaje) {
        for (ManejadorCliente cliente : clientes) {
            cliente.enviar(mensaje);
        }
    }

    public void removerCliente(ManejadorCliente cliente) {
        clientes.remove(cliente);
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
