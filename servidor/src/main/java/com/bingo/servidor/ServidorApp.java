package com.bingo.servidor;

import com.bingo.comun.modelo.Usuario;
import com.bingo.servidor.bd.ConexionSQLite;
import com.bingo.servidor.bd.UsuarioDAO;
import com.bingo.servidor.red.ServidorTCP;
import com.bingo.servidor.ui.ComponentesBingo;
import com.bingo.servidor.ui.PanelControlPartida;
import com.bingo.servidor.ui.PanelUsuariosView;
import javafx.application.Application;
import javafx.application.Platform;
import javafx.geometry.Insets;
import javafx.geometry.Pos;
import javafx.scene.Scene;
import javafx.scene.control.*;
import javafx.scene.layout.*;
import javafx.scene.paint.Color;
import javafx.scene.shape.Circle;
import javafx.stage.Stage;

/**
 * Aplicación JavaFX 21 del Servidor (Panel de Administración de Bingo en Red).
 */
public class ServidorApp extends Application {

    private static final String THEME_CSS = "/styles/bingo-theme.css";

    private Stage primaryStage;
    private ServidorTCP servidorTCP;

    // Indicadores de telemetria en la barra superior
    private Label lblLanValor;
    private Label lblConectadosValor;
    private Label lblPozoValor;

    private PanelControlPartida panelControl;
    private PanelUsuariosView panelUsuarios;

    @Override
    public void start(Stage stage) {
        this.primaryStage = stage;
        ConexionSQLite.inicializarBD();

        // Garantizar que el usuario admin por defecto exista
        UsuarioDAO dao = new UsuarioDAO();
        if (dao.listarUsuarios().isEmpty()) {
            dao.registrarUsuario(new Usuario("admin", "Administrador", "0414-0000000", 0.0, true), "admin123");
        }

        stage.setTitle("Bingo en Red - Panel de Administración");
        stage.setOnCloseRequest(e -> detenerServidorYLimpiar());
        mostrarPantallaLoginAdmin();
        stage.show();
    }

    private void mostrarPantallaLoginAdmin() {
        VBox card = new VBox(14);
        card.getStyleClass().add("login-card");
        card.setMaxWidth(420);
        card.setAlignment(Pos.CENTER_LEFT);

        Label titulo = new Label("BINGO EN RED");
        titulo.getStyleClass().add("brand-title-lg");

        Label subtitulo = new Label("Panel de Administración (Superusuario)");
        subtitulo.getStyleClass().add("brand-subtitle");

        VBox header = new VBox(4, titulo, subtitulo);
        header.setAlignment(Pos.CENTER);
        header.setPadding(new Insets(0, 0, 8, 0));

        Label lblPuerto = new Label("Puerto TCP");
        lblPuerto.getStyleClass().add("field-label");
        TextField txtPuerto = new TextField("5000");
        txtPuerto.setPromptText("5000");

        Label lblId = new Label("ID de Administrador");
        lblId.getStyleClass().add("field-label");
        TextField txtId = new TextField("admin");
        txtId.setPromptText("admin");

        Label lblPass = new Label("Contraseña");
        lblPass.getStyleClass().add("field-label");
        PasswordField txtPass = new PasswordField();
        txtPass.setPromptText("Contraseña (por defecto: admin123)");

        Label lblError = new Label();
        lblError.getStyleClass().add("error-label");
        lblError.setWrapText(true);

        Button btnIngresar = new Button("Iniciar Servidor e Ingresar");
        btnIngresar.getStyleClass().add("btn-primary");
        btnIngresar.setMaxWidth(Double.MAX_VALUE);
        btnIngresar.setDefaultButton(true);

        btnIngresar.setOnAction(e -> {
            lblError.setText("");
            int puerto;
            try {
                puerto = Integer.parseInt(txtPuerto.getText().trim());
                if (puerto < 1024 || puerto > 65535) {
                    lblError.setText("El puerto debe estar entre 1024 y 65535.");
                    return;
                }
            } catch (NumberFormatException ex) {
                lblError.setText("Ingrese un puerto TCP válido.");
                return;
            }

            String id = txtId.getText().trim();
            String pass = txtPass.getText();
            if (id.isEmpty() || pass.isEmpty()) {
                lblError.setText("Complete el ID y la contraseña.");
                return;
            }

            UsuarioDAO dao = new UsuarioDAO();
            Usuario usuario = dao.validarLogin(id, pass);
            if (usuario == null) {
                lblError.setText("Credenciales incorrectas.");
                return;
            }
            if (!usuario.isEsAdmin()) {
                lblError.setText("Acceso denegado: la cuenta '" + id + "' no tiene permisos de superusuario.");
                return;
            }

            try {
                servidorTCP = new ServidorTCP(puerto);
                servidorTCP.inicializarUsuariosPorDefecto();
                servidorTCP.iniciar();
                mostrarDashboard(usuario);
            } catch (Exception ex) {
                lblError.setText("No se pudo iniciar el servidor: " + ex.getMessage());
                detenerServidorYLimpiar();
            }
        });

        card.getChildren().addAll(header, lblPuerto, txtPuerto, lblId, txtId, lblPass, txtPass, lblError, btnIngresar);

        StackPane root = new StackPane(card);
        root.setPadding(new Insets(32));

        Scene scene = new Scene(root, 560, 560);
        aplicarTema(scene);
        primaryStage.setScene(scene);
        primaryStage.setMinWidth(520);
        primaryStage.setMinHeight(520);
        primaryStage.centerOnScreen();
        Platform.runLater(txtPass::requestFocus);
    }

    private void mostrarDashboard(Usuario admin) {
        BorderPane root = new BorderPane();

        // Top Navbar
        HBox navbar = crearNavbar(admin);
        root.setTop(navbar);

        // Tabs
        panelControl = new PanelControlPartida(servidorTCP);
        panelUsuarios = new PanelUsuariosView(servidorTCP);

        Tab tabControl = new Tab("Control de Partida", panelControl);
        tabControl.setClosable(false);

        Tab tabUsuarios = new Tab("Usuarios y Saldos", panelUsuarios);
        tabUsuarios.setClosable(false);

        TabPane tabs = new TabPane(tabControl, tabUsuarios);
        root.setCenter(tabs);

        // Conectar callbacks en tiempo real desde ServidorTCP
        servidorTCP.setAlActualizarEstado(() -> Platform.runLater(this::refrescarTodo));
        servidorTCP.setAlRegistrarEvento(linea -> Platform.runLater(() -> {
            if (panelControl != null) {
                panelControl.agregarEvento(linea);
            }
        }));

        panelControl.agregarEvento("Sesión iniciada como " + admin.getNombre() + " (" + admin.getId() + ")");
        panelControl.agregarEvento("Servidor TCP activo en " + ComponentesBingo.detectarIpLan() + ":" + servidorTCP.getPuertoLocal());

        Scene scene = new Scene(root, 1280, 820);
        aplicarTema(scene);
        primaryStage.setScene(scene);
        primaryStage.setMinWidth(1160);
        primaryStage.setMinHeight(740);
        primaryStage.centerOnScreen();
        refrescarTodo();
    }

    private HBox crearNavbar(Usuario admin) {
        HBox nav = new HBox(16);
        nav.getStyleClass().add("navbar");
        nav.setAlignment(Pos.CENTER_LEFT);

        Label brand = new Label("BINGO EN RED");
        brand.getStyleClass().add("brand-title");

        Label badgeRol = new Label("ADMIN | " + admin.getNombre());
        badgeRol.getStyleClass().add("muted-label");

        VBox brandBox = new VBox(1, brand, badgeRol);

        // Bloque de estado en linea
        Circle puntoActivo = new Circle(3.5, Color.web("#34D399"));
        Label lblActivo = new Label("Activo");
        lblActivo.getStyleClass().add("nav-kpi-value-online");
        HBox valorEstado = new HBox(6, puntoActivo, lblActivo);
        valorEstado.setAlignment(Pos.CENTER_LEFT);
        VBox kpiEstado = crearBloqueKpi("ESTADO", valorEstado);

        // Bloque de direccion LAN
        String ipLan = ComponentesBingo.detectarIpLan();
        lblLanValor = new Label(ipLan + ":" + servidorTCP.getPuertoLocal());
        lblLanValor.getStyleClass().add("nav-kpi-value");
        VBox kpiLan = crearBloqueKpi("DIRECCION LAN", lblLanValor);

        // Bloque de jugadores conectados
        lblConectadosValor = new Label("0 (TCP: 0)");
        lblConectadosValor.getStyleClass().add("nav-kpi-value");
        VBox kpiConectados = crearBloqueKpi("CONECTADOS", lblConectadosValor);

        // Bloque de pozo acumulado
        lblPozoValor = new Label("$0.00");
        lblPozoValor.getStyleClass().add("nav-kpi-value-gold");
        VBox kpiPozo = crearBloqueKpi("POZO ACUMULADO", lblPozoValor);

        Region spacer = new Region();
        HBox.setHgrow(spacer, Priority.ALWAYS);

        Button btnDetener = new Button("Detener y Salir");
        btnDetener.getStyleClass().add("btn-nav-exit");
        btnDetener.setOnAction(e -> {
            detenerServidorYLimpiar();
            Platform.exit();
        });

        nav.getChildren().addAll(
                brandBox,
                crearDivisorNav(), kpiEstado,
                crearDivisorNav(), kpiLan,
                crearDivisorNav(), kpiConectados,
                crearDivisorNav(), kpiPozo,
                spacer,
                btnDetener
        );
        return nav;
    }

    private VBox crearBloqueKpi(String etiqueta, javafx.scene.Node valor) {
        Label lblTitulo = new Label(etiqueta);
        lblTitulo.getStyleClass().add("nav-kpi-label");
        VBox bloque = new VBox(1, lblTitulo, valor);
        bloque.getStyleClass().add("nav-kpi");
        bloque.setAlignment(Pos.CENTER_LEFT);
        return bloque;
    }

    private Region crearDivisorNav() {
        Region divisor = new Region();
        divisor.getStyleClass().add("nav-divider");
        return divisor;
    }

    private void refrescarTodo() {
        if (servidorTCP == null) return;
        int conectados = servidorTCP.getUsuariosConectados().size();
        int sockets = servidorTCP.getCantidadClientesConectados();
        double pozo = servidorTCP.getGestorPartida().getPozoAcumulado();

        if (lblConectadosValor != null) {
            lblConectadosValor.setText(conectados + " (TCP: " + sockets + ")");
        }
        if (lblPozoValor != null) {
            lblPozoValor.setText(String.format("$%.2f", pozo));
        }
        if (panelControl != null) {
            panelControl.actualizarEstado();
        }
        if (panelUsuarios != null) {
            panelUsuarios.refrescarTabla();
        }
    }

    private void detenerServidorYLimpiar() {
        if (servidorTCP != null) {
            servidorTCP.detener();
            servidorTCP = null;
        }
        ConexionSQLite.cerrarConexion();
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
