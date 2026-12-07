package com.bingo.cliente;

import com.bingo.cliente.red.ClienteTCP;
import com.bingo.comun.modelo.Usuario;
import com.bingo.comun.protocolo.TipoMensaje;
import javafx.application.Application;
import javafx.scene.Scene;
import javafx.scene.control.Button;
import javafx.scene.control.Label;
import javafx.scene.layout.VBox;
import javafx.stage.Stage;

public class ClienteApp extends Application {
    private final ClienteTCP clienteTCP = new ClienteTCP();

    @Override
    public void start(Stage stage) {
        Label estado = new Label("Desconectado");
        Button btnProbar = new Button("Conectar y probar Login AES");

        btnProbar.setOnAction(e -> {
            try {
                clienteTCP.conectar("127.0.0.1", 5000, msg -> {
                    if (msg.getTipo() == TipoMensaje.LOGIN_OK) {
                        Usuario u = msg.obtenerDatos(Usuario.class);
                        estado.setText("Conectado como: " + u.getNombre() + " | Saldo: $" + u.getSaldo());
                    } else {
                        estado.setText("Respuesta: " + msg.getTipo() + " -> " + msg.getPayload());
                    }
                });
                clienteTCP.enviarLogin("jugador01", "clave123");
            } catch (Exception ex) {
                estado.setText("Error: " + ex.getMessage());
            }
        });

        VBox root = new VBox(15, estado, btnProbar);
        root.setStyle("-fx-alignment: center; -fx-padding: 20;");
        stage.setTitle("Bingo LAN - Jugador");
        stage.setScene(new Scene(root, 450, 250));
        stage.setOnCloseRequest(e -> clienteTCP.desconectar());
        stage.show();
    }

    public static void main(String[] args) {
        launch(args);
    }
}