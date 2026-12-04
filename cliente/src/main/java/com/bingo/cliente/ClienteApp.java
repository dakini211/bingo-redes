package com.bingo.cliente;

import javafx.application.Application;
import javafx.scene.Scene;
import javafx.scene.control.Label;
import javafx.scene.layout.StackPane;
import javafx.stage.Stage;

public class ClienteApp extends Application {
    @Override
    public void start(Stage stage) {
        Label titulo = new Label("Cliente de Bingo - Listo");
        Scene scene = new Scene(new StackPane(titulo), 500, 350);
        stage.setTitle("Bingo LAN - Jugador");
        stage.setScene(scene);
        stage.show();
    }

    public static void main(String[] args) {
        launch(args);
    }
}