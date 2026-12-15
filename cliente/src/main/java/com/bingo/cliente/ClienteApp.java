package com.bingo.cliente;

import com.bingo.cliente.red.ClienteTCP;
import com.bingo.cliente.ui.ArenaJugadorView;
import com.bingo.comun.modelo.Carton;
import com.bingo.comun.modelo.TipoJuego;
import com.bingo.comun.modelo.Usuario;
import com.bingo.comun.protocolo.Mensaje;
import com.google.gson.JsonObject;
import com.google.gson.reflect.TypeToken;
import javafx.application.Application;
import javafx.application.Platform;
import javafx.geometry.Insets;
import javafx.geometry.Pos;
import javafx.scene.Scene;
import javafx.scene.control.*;
import javafx.scene.layout.HBox;
import javafx.scene.layout.Priority;
import javafx.scene.layout.StackPane;
import javafx.scene.layout.VBox;
import javafx.stage.Stage;

import java.lang.reflect.Type;
import java.util.List;

/**
 * Aplicación JavaFX 21 del Cliente Jugador de Bingo en Red.
 */
public class ClienteApp extends Application {

    private static final String THEME_CSS = "/styles/bingo-theme.css";

    private final ClienteTCP clienteTCP = new ClienteTCP();
    private Stage primaryStage;
    private ArenaJugadorView arenaView;

    // Controles de la pantalla de login
    private Label lblEstadoLogin;
    private Button btnConectar;

    @Override
    public void start(Stage stage) {
        this.primaryStage = stage;
        stage.setTitle("Bingo en Red - Jugador");
        stage.setOnCloseRequest(e -> {
            if (arenaView != null) {
                arenaView.cancelarTodosLosTemporizadores();
            }
            clienteTCP.desconectar();
        });

        clienteTCP.setAlDesconectar(() -> {
            if (arenaView != null) {
                arenaView.cancelarTodosLosTemporizadores();
                arenaView = null;
                mostrarPantallaLogin("Se perdió la conexión con el servidor.");
            } else if (lblEstadoLogin != null && btnConectar != null) {
                btnConectar.setDisable(false);
                btnConectar.setText("Conectar e Ingresar");
                lblEstadoLogin.setText("Conexión cerrada por el servidor.");
            }
        });

        mostrarPantallaLogin(null);
        stage.show();
    }

    private void mostrarPantallaLogin(String mensajeInicial) {
        VBox card = new VBox(12);
        card.getStyleClass().add("login-card");
        card.setMaxWidth(440);
        card.setAlignment(Pos.CENTER_LEFT);

        Label titulo = new Label("BINGO EN RED");
        titulo.getStyleClass().add("brand-title-lg");

        Label subtitulo = new Label("Acceso de Jugador");
        subtitulo.getStyleClass().add("brand-subtitle");

        VBox header = new VBox(4, titulo, subtitulo);
        header.setAlignment(Pos.CENTER);
        header.setPadding(new Insets(0, 0, 6, 0));

        // IP y Puerto en fila
        Label lblIp = new Label("IP del Servidor");
        lblIp.getStyleClass().add("field-label");
        TextField txtIp = new TextField("127.0.0.1");
        txtIp.setPromptText("Ej. 192.168.1.10");

        Label lblPuerto = new Label("Puerto");
        lblPuerto.getStyleClass().add("field-label");
        TextField txtPuerto = new TextField("5000");
        txtPuerto.setPrefWidth(100);

        VBox boxIp = new VBox(5, lblIp, txtIp);
        HBox.setHgrow(boxIp, Priority.ALWAYS);
        VBox boxPuerto = new VBox(5, lblPuerto, txtPuerto);
        HBox filaRed = new HBox(10, boxIp, boxPuerto);

        Label lblId = new Label("ID de Usuario");
        lblId.getStyleClass().add("field-label");
        TextField txtId = new TextField();
        txtId.setPromptText("Ej. jugador01");

        Label lblPass = new Label("Contraseña");
        lblPass.getStyleClass().add("field-label");
        PasswordField txtPass = new PasswordField();
        txtPass.setPromptText("Ingrese su contraseña");

        Label lblCifrado = new Label("ID y contraseña cifrados con AES-128");
        lblCifrado.getStyleClass().add("login-footer-caption");
        lblCifrado.setMaxWidth(Double.MAX_VALUE);
        lblCifrado.setAlignment(Pos.CENTER);

        lblEstadoLogin = new Label(mensajeInicial != null ? mensajeInicial : "");
        lblEstadoLogin.getStyleClass().add("error-label");
        lblEstadoLogin.setWrapText(true);

        btnConectar = new Button("Conectar e Ingresar");
        btnConectar.getStyleClass().add("btn-primary");
        btnConectar.setMaxWidth(Double.MAX_VALUE);
        btnConectar.setDefaultButton(true);

        btnConectar.setOnAction(e -> intentarConectarYLogin(
                txtIp.getText().trim(),
                txtPuerto.getText().trim(),
                txtId.getText().trim(),
                txtPass.getText()
        ));

        card.getChildren().addAll(
                header, filaRed,
                lblId, txtId,
                lblPass, txtPass,
                lblEstadoLogin,
                btnConectar,
                lblCifrado
        );

        StackPane root = new StackPane(card);
        root.setPadding(new Insets(32));

        Scene scene = new Scene(root, 580, 600);
        aplicarTema(scene);
        primaryStage.setScene(scene);
        primaryStage.setMinWidth(520);
        primaryStage.setMinHeight(540);
        primaryStage.centerOnScreen();
        Platform.runLater(txtId::requestFocus);
    }

    private void intentarConectarYLogin(String ip, String puertoStr, String id, String pass) {
        lblEstadoLogin.setText("");
        if (ip.isEmpty() || id.isEmpty() || pass.isEmpty()) {
            lblEstadoLogin.setText("Complete la IP, el ID de usuario y la contraseña.");
            return;
        }
        int puerto;
        try {
            puerto = Integer.parseInt(puertoStr);
            if (puerto < 1 || puerto > 65535) {
                lblEstadoLogin.setText("Puerto fuera de rango (1 - 65535).");
                return;
            }
        } catch (NumberFormatException ex) {
            lblEstadoLogin.setText("Ingrese un número de puerto válido.");
            return;
        }

        btnConectar.setDisable(true);
        btnConectar.setText("Conectando...");

        Thread hiloConexion = new Thread(() -> {
            try {
                clienteTCP.conectar(ip, puerto, this::procesarMensajeServidor);
                clienteTCP.enviarLogin(id, pass);
            } catch (Exception ex) {
                Platform.runLater(() -> {
                    btnConectar.setDisable(false);
                    btnConectar.setText("Conectar e Ingresar");
                    lblEstadoLogin.setText("No se pudo conectar a " + ip + ":" + puerto + " (" + ex.getMessage() + ")");
                });
            }
        }, "Hilo-Conexion-Login");
        hiloConexion.setDaemon(true);
        hiloConexion.start();
    }

    private void procesarMensajeServidor(Mensaje msg) {
        if (msg == null || msg.getTipo() == null) return;

        switch (msg.getTipo()) {
            case LOGIN_OK -> {
                Usuario usuario = msg.obtenerDatos(Usuario.class);
                if (usuario != null) {
                    abrirArenaJugador(usuario);
                }
            }
            case LOGIN_ERROR -> {
                String detalle = msg.obtenerDatos(String.class);
                clienteTCP.desconectar();
                if (btnConectar != null) {
                    btnConectar.setDisable(false);
                    btnConectar.setText("Conectar e Ingresar");
                }
                if (lblEstadoLogin != null) {
                    lblEstadoLogin.setText(detalle != null ? detalle : "Credenciales incorrectas.");
                }
            }
            case CARTONES_ASIGNADOS -> {
                if (arenaView != null) {
                    Type tipoLista = new TypeToken<List<Carton>>() {}.getType();
                    List<Carton> cartones = msg.obtenerDatos(tipoLista);
                    arenaView.alRecibirCartones(cartones);
                }
            }
            case ACTUALIZAR_SALDO -> {
                if (arenaView != null) {
                    Double nuevoSaldo = msg.obtenerDatos(Double.class);
                    if (nuevoSaldo != null) {
                        arenaView.actualizarSaldo(nuevoSaldo);
                    }
                }
            }
            case INICIO_JUEGO -> {
                if (arenaView != null) {
                    JsonObject datos = msg.obtenerDatos(JsonObject.class);
                    if (datos != null && datos.has("modalidad")) {
                        TipoJuego mod = TipoJuego.valueOf(datos.get("modalidad").getAsString());
                        arenaView.alIniciarJuego(mod);
                    }
                }
            }
            case BOLITA -> {
                if (arenaView != null) {
                    JsonObject datos = msg.obtenerDatos(JsonObject.class);
                    if (datos != null && datos.has("numero")) {
                        int turno = datos.has("turno") ? datos.get("turno").getAsInt() : 0;
                        int numero = datos.get("numero").getAsInt();
                        arenaView.alRecibirBolita(turno, numero);
                    }
                }
            }
            case GANADOR -> {
                if (arenaView != null) {
                    JsonObject info = msg.obtenerDatos(JsonObject.class);
                    if (info != null) {
                        arenaView.alRecibirGanador(info);
                    }
                }
            }
            case BINGO_INVALIDO, ERROR -> {
                String texto = msg.obtenerDatos(String.class);
                if (arenaView != null) {
                    arenaView.alRecibirError(texto);
                } else if (lblEstadoLogin != null) {
                    lblEstadoLogin.setText(texto != null ? texto : "Error del servidor.");
                }
            }
            default -> {
            }
        }
    }

    private void abrirArenaJugador(Usuario usuario) {
        arenaView = new ArenaJugadorView(clienteTCP, usuario, () -> {
            clienteTCP.desconectar();
            arenaView = null;
            mostrarPantallaLogin("Sesión cerrada correctamente.");
        });

        Scene scene = new Scene(arenaView, 1280, 820);
        aplicarTema(scene);
        primaryStage.setTitle("Bingo en Red - " + usuario.getNombre() + " (" + usuario.getId() + ")");
        primaryStage.setScene(scene);
        primaryStage.setMinWidth(1160);
        primaryStage.setMinHeight(740);
        primaryStage.centerOnScreen();
    }

    private void aplicarTema(Scene scene) {
        var cssUrl = getClass().getResource(THEME_CSS);
        if (cssUrl != null) {
            scene.getStylesheets().add(cssUrl.toExternalForm());
        }
    }

    public static void main(String[] args) {
        launch(args);
    }
}
