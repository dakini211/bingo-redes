package com.bingo.servidor;

import com.bingo.servidor.bd.ConexionSQLite;
import com.bingo.servidor.red.ServidorTCP;
import javafx.application.Application;
import javafx.geometry.Pos;
import javafx.scene.Scene;
import javafx.scene.control.Button;
import javafx.scene.control.Label;
import javafx.scene.layout.VBox;
import javafx.stage.Stage;

public class ServidorApp extends Application {
    private ServidorTCP servidorTCP;

    @Override
    public void start(Stage stage) {
        ConexionSQLite.inicializarBD();
        servidorTCP = new ServidorTCP(5000);
        servidorTCP.inicializarUsuariosPorDefecto();
        servidorTCP.iniciar();

        Label titulo = new Label("Servidor de Bingo - Escuchando en puerto 5000 (SQLite activo)");
        Label estado = new Label("Esperando conexiones...");
        Button btnInicializar = new Button("Inicializar usuarios según conectados");
        btnInicializar.setOnAction(e -> {
            int conectados = servidorTCP.getCantidadClientesConectados();
            int creados = servidorTCP.inicializarJugadoresSegunConectados();
            estado.setText("Conectados: " + conectados + " | Jugadores nuevos creados: " + creados);
        });

        VBox layout = new VBox(12, titulo, btnInicializar, estado);
        layout.setAlignment(Pos.CENTER);

        stage.setTitle("Bingo LAN - Administrador");
        stage.setScene(new Scene(layout, 500, 350));
        stage.setOnCloseRequest(e -> {
            servidorTCP.detener();
            ConexionSQLite.cerrarConexion();
        });
        stage.show();
    }

    public static void main(String[] args) {
        launch(args);
    }
}