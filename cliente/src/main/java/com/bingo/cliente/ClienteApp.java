package com.bingo.cliente;

import com.bingo.cliente.red.ClienteTCP;
import com.bingo.comun.modelo.Carton;
import com.bingo.comun.modelo.Usuario;
import com.bingo.comun.protocolo.TipoMensaje;
import com.google.gson.reflect.TypeToken;
import javafx.application.Application;
import javafx.scene.Scene;
import javafx.scene.control.Button;
import javafx.scene.control.Label;
import javafx.scene.layout.VBox;
import javafx.stage.Stage;

import java.lang.reflect.Type;
import java.util.List;

public class ClienteApp extends Application {
    private final ClienteTCP clienteTCP = new ClienteTCP();

    @Override
    public void start(Stage stage) {
        Label estado = new Label("Desconectado");
        Button btnProbar = new Button("Conectar y probar Login AES");
        Button btnComprar = new Button("Comprar 1 Cartón ($10)");
        btnComprar.setDisable(true);

        btnProbar.setOnAction(e -> {
            try {
                if (!clienteTCP.isConectado()) {
                    clienteTCP.conectar("127.0.0.1", 5000, msg -> {
                        switch (msg.getTipo()) {
                            case LOGIN_OK -> {
                                Usuario u = msg.obtenerDatos(Usuario.class);
                                estado.setText("Conectado como: " + u.getNombre() + " | Saldo: $" + u.getSaldo());
                                btnComprar.setDisable(false);
                            }
                            case CARTONES_ASIGNADOS -> {
                                Type tipoLista = new TypeToken<List<Carton>>() {}.getType();
                                List<Carton> cartones = msg.obtenerDatos(tipoLista);
                                estado.setText("Cartones asignados: " + cartones.size()
                                        + " (Serial: " + cartones.get(0).getSerial() + ")");
                            }
                            case ACTUALIZAR_SALDO -> {
                                Double nuevoSaldo = msg.obtenerDatos(Double.class);
                                estado.setText(estado.getText() + " | Saldo actual: $" + nuevoSaldo);
                            }
                            default -> estado.setText("Respuesta: " + msg.getTipo() + " -> " + msg.getPayload());
                        }
                    });
                }
                clienteTCP.enviarLogin("jugador01", "clave123");
            } catch (Exception ex) {
                estado.setText("Error: " + ex.getMessage());
            }
        });

        btnComprar.setOnAction(e -> clienteTCP.enviarCompraCartones(1));

        VBox root = new VBox(15, estado, btnProbar, btnComprar);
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