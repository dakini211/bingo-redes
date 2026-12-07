package com.bingo.servidor;

import com.bingo.servidor.red.ServidorTCP;
import javafx.application.Application;
import javafx.scene.Scene;
import javafx.scene.control.Label;
import javafx.scene.layout.StackPane;
import javafx.stage.Stage;

public class ServidorApp extends Application {
    private ServidorTCP servidorTCP;

    @Override
    public void start(Stage stage) {
        servidorTCP = new ServidorTCP(5000);
        servidorTCP.iniciar();

        Label titulo = new Label("Servidor de Bingo - Escuchando en puerto 5000");
        stage.setTitle("Bingo LAN - Administrador");
        stage.setScene(new Scene(new StackPane(titulo), 500, 350));
        stage.setOnCloseRequest(e -> servidorTCP.detener());
        stage.show();
    }

    public static void main(String[] args) {
        launch(args);
    }
}