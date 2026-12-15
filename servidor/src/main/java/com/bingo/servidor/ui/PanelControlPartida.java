package com.bingo.servidor.ui;

import com.bingo.comun.logica.ValidadorCarton;
import com.bingo.comun.modelo.TipoJuego;
import com.bingo.comun.modelo.Usuario;
import com.bingo.servidor.logica.GestorPartida;
import com.bingo.servidor.red.ServidorTCP;
import javafx.collections.FXCollections;
import javafx.collections.ObservableList;
import javafx.geometry.Insets;
import javafx.geometry.Pos;
import javafx.scene.control.*;
import javafx.scene.layout.*;
import javafx.util.StringConverter;

import java.util.List;
import java.util.Set;

/**
 * Pestaña principal del administrador: Biombo en vivo, controles de partida,
 * Tablero Maestro (1-75), lista de jugadores conectados y registro de eventos.
 */
public class PanelControlPartida extends HBox {

    private final ServidorTCP servidorTCP;

    // Hero Biombo
    private final VBox circuloBolita = new VBox(2);
    private final Label lblLetraBolita = new Label("-");
    private final Label lblNumeroBolita = new Label("--");
    private final Label lblTurno = new Label("Turno 0 / 75");
    private final Label lblRestantes = new Label("Restantes: 75");
    private final Label lblEstadoPartida = new Label("En espera de inicio");
    private final HBox stripRecientes = new HBox(6);

    // Controles
    private final ComboBox<TipoJuego> comboModalidad = new ComboBox<>();
    private final StackPane contenedorPatron = new StackPane();
    private final TextField txtPrecio = new TextField("10.00");
    private final Button btnIniciar = new Button("Iniciar Partida");
    private final Button btnSacarBolita = new Button("Sacar Bolita del Biombo");
    private final Button btnNuevaRonda = new Button("Nueva Ronda");
    private final Label lblFeedbackControl = new Label();

    // Tablero Maestro
    private final TableroMaestroView tableroMaestro = new TableroMaestroView();

    // Rail derecho
    private final ObservableList<String> itemsJugadores = FXCollections.observableArrayList();
    private final ListView<String> listaJugadores = new ListView<>(itemsJugadores);
    private final ObservableList<String> itemsLog = FXCollections.observableArrayList();
    private final ListView<String> listaLog = new ListView<>(itemsLog);

    private Integer ultimaBolitaMostrada = null;

    public PanelControlPartida(ServidorTCP servidorTCP) {
        this.servidorTCP = servidorTCP;
        setSpacing(16);
        setPadding(new Insets(16));

        VBox columnaPrincipal = new VBox(16);
        HBox.setHgrow(columnaPrincipal, Priority.ALWAYS);

        HBox filaSuperior = new HBox(16, crearTarjetaBiombo(), crearTarjetaControles());
        HBox.setHgrow(filaSuperior.getChildren().get(0), Priority.SOMETIMES);
        HBox.setHgrow(filaSuperior.getChildren().get(1), Priority.ALWAYS);

        columnaPrincipal.getChildren().addAll(filaSuperior, tableroMaestro);

        VBox railDerecho = crearRailDerecho();
        railDerecho.setPrefWidth(330);
        railDerecho.setMinWidth(300);
        railDerecho.setMaxWidth(360);

        getChildren().addAll(columnaPrincipal, railDerecho);
        actualizarEstado();
    }

    private VBox crearTarjetaBiombo() {
        VBox card = new VBox(12);
        card.getStyleClass().add("card");
        card.setPrefWidth(360);
        card.setMinWidth(320);

        Label titulo = new Label("Biombo en Vivo");
        titulo.getStyleClass().add("section-title");
        lblEstadoPartida.getStyleClass().add("muted-label");

        HBox header = new HBox(8, titulo, lblEstadoPartida);
        header.setAlignment(Pos.CENTER_LEFT);
        HBox.setHgrow(titulo, Priority.ALWAYS);
        titulo.setMaxWidth(Double.MAX_VALUE);

        lblLetraBolita.getStyleClass().add("ball-letter");
        lblNumeroBolita.getStyleClass().add("ball-number");
        circuloBolita.getChildren().addAll(lblLetraBolita, lblNumeroBolita);
        circuloBolita.getStyleClass().addAll("ball-hero", "ball-idle");

        lblTurno.setStyle("-fx-font-size: 16px; -fx-font-weight: bold;");
        lblRestantes.getStyleClass().add("muted-label");
        VBox stats = new VBox(6, lblTurno, lblRestantes);
        stats.setAlignment(Pos.CENTER_LEFT);

        HBox centro = new HBox(18, circuloBolita, stats);
        centro.setAlignment(Pos.CENTER_LEFT);
        centro.setPadding(new Insets(4, 0, 4, 0));

        Label lblRecientes = new Label("Últimas 6 bolitas");
        lblRecientes.getStyleClass().add("muted-label");
        stripRecientes.setAlignment(Pos.CENTER_LEFT);
        stripRecientes.setMinHeight(30);

        card.getChildren().addAll(header, centro, lblRecientes, stripRecientes);
        return card;
    }

    private VBox crearTarjetaControles() {
        VBox card = new VBox(12);
        card.getStyleClass().add("card");

        Label titulo = new Label("Control de Partida");
        titulo.getStyleClass().add("section-title");

        comboModalidad.setItems(FXCollections.observableArrayList(TipoJuego.values()));
        comboModalidad.setValue(TipoJuego.LINEA_HORIZONTAL);
        comboModalidad.setMaxWidth(Double.MAX_VALUE);
        comboModalidad.setConverter(new StringConverter<>() {
            @Override
            public String toString(TipoJuego tipo) {
                return tipo == null ? "" : tipo.getDescripcion();
            }

            @Override
            public TipoJuego fromString(String s) {
                return null;
            }
        });
        comboModalidad.valueProperty().addListener((obs, oldVal, newVal) -> actualizarVistaPatron(newVal));
        actualizarVistaPatron(comboModalidad.getValue());

        contenedorPatron.setPadding(new Insets(8));
        contenedorPatron.setStyle("-fx-background-color: #0F141D; -fx-background-radius: 10; -fx-border-color: #263248; -fx-border-radius: 10;");
        contenedorPatron.setMinSize(84, 84);
        contenedorPatron.setMaxSize(84, 84);

        Label lblMod = new Label("Modalidad de Victoria");
        lblMod.getStyleClass().add("field-label");
        Label lblPrecio = new Label("Precio por Cartón ($)");
        lblPrecio.getStyleClass().add("field-label");

        txtPrecio.setPrefWidth(110);
        Button btnAplicarPrecio = new Button("Aplicar");
        btnAplicarPrecio.setOnAction(e -> aplicarPrecio());

        HBox filaPrecio = new HBox(8, txtPrecio, btnAplicarPrecio);
        filaPrecio.setAlignment(Pos.CENTER_LEFT);

        VBox campos = new VBox(6, lblMod, comboModalidad, lblPrecio, filaPrecio);
        HBox.setHgrow(campos, Priority.ALWAYS);

        HBox configRow = new HBox(14, campos, contenedorPatron);
        configRow.setAlignment(Pos.CENTER_LEFT);

        btnIniciar.getStyleClass().add("btn-success");
        btnIniciar.setMaxWidth(Double.MAX_VALUE);
        btnIniciar.setOnAction(e -> iniciarPartida());

        btnSacarBolita.getStyleClass().add("btn-primary");
        btnSacarBolita.setMaxWidth(Double.MAX_VALUE);
        btnSacarBolita.setStyle("-fx-font-size: 15px; -fx-padding: 12 18 12 18;");
        btnSacarBolita.setOnAction(e -> sacarBolita());

        btnNuevaRonda.getStyleClass().add("btn-warning");
        btnNuevaRonda.setMaxWidth(Double.MAX_VALUE);
        btnNuevaRonda.setOnAction(e -> nuevaRonda());

        HBox filaBotones = new HBox(10, btnIniciar, btnNuevaRonda);
        HBox.setHgrow(btnIniciar, Priority.ALWAYS);
        HBox.setHgrow(btnNuevaRonda, Priority.ALWAYS);

        lblFeedbackControl.getStyleClass().add("muted-label");

        card.getChildren().addAll(titulo, configRow, btnSacarBolita, filaBotones, lblFeedbackControl);
        return card;
    }

    private VBox crearRailDerecho() {
        VBox rail = new VBox(14);

        VBox cardJugadores = new VBox(8);
        cardJugadores.getStyleClass().add("card");
        Label lblJug = new Label("Jugadores Conectados");
        lblJug.getStyleClass().add("section-title");
        listaJugadores.setPrefHeight(220);
        listaJugadores.setPlaceholder(new Label("Sin jugadores autenticados"));
        VBox.setVgrow(listaJugadores, Priority.ALWAYS);
        cardJugadores.getChildren().addAll(lblJug, listaJugadores);

        VBox cardLog = new VBox(8);
        cardLog.getStyleClass().add("card");
        Label lblLog = new Label("Registro de Actividad");
        lblLog.getStyleClass().add("section-title");
        listaLog.setPlaceholder(new Label("Esperando eventos..."));
        VBox.setVgrow(listaLog, Priority.ALWAYS);
        VBox.setVgrow(cardLog, Priority.ALWAYS);
        cardLog.getChildren().addAll(lblLog, listaLog);

        rail.getChildren().addAll(cardJugadores, cardLog);
        return rail;
    }

    private void actualizarVistaPatron(TipoJuego modalidad) {
        contenedorPatron.getChildren().setAll(ComponentesBingo.crearVistaPatron(modalidad, true));
    }

    private void aplicarPrecio() {
        try {
            double precio = Double.parseDouble(txtPrecio.getText().trim().replace(",", "."));
            if (precio <= 0) {
                mostrarFeedback("El precio debe ser mayor a $0.", true);
                return;
            }
            servidorTCP.getGestorPartida().setPrecioCarton(precio);
            txtPrecio.setText(String.format("%.2f", precio));
            mostrarFeedback("Precio por cartón actualizado a $" + String.format("%.2f", precio), false);
        } catch (NumberFormatException ex) {
            mostrarFeedback("Ingrese un precio numérico válido.", true);
        }
    }

    private void iniciarPartida() {
        aplicarPrecio();
        TipoJuego modalidad = comboModalidad.getValue();
        if (modalidad == null) {
            mostrarFeedback("Seleccione una modalidad de juego.", true);
            return;
        }
        ultimaBolitaMostrada = null;
        servidorTCP.iniciarPartida(modalidad);
        mostrarFeedback("Partida iniciada en modalidad: " + modalidad.getDescripcion(), false);
        actualizarEstado();
    }

    private void sacarBolita() {
        int bolita = servidorTCP.sacarYEnviarBolita();
        if (bolita == -1) {
            mostrarFeedback("No quedan bolitas o no hay partida en curso.", true);
        } else {
            mostrarFeedback("Bolita cantada: " + ValidadorCarton.formatearBolita(bolita), false);
        }
        actualizarEstado();
    }

    private void nuevaRonda() {
        ultimaBolitaMostrada = null;
        servidorTCP.reiniciarRonda();
        mostrarFeedback("Nueva ronda lista. Los jugadores pueden comprar cartones.", false);
        actualizarEstado();
    }

    private void mostrarFeedback(String texto, boolean esError) {
        lblFeedbackControl.setText(texto);
        lblFeedbackControl.getStyleClass().removeAll("muted-label", "error-label", "success-label");
        lblFeedbackControl.getStyleClass().add(esError ? "error-label" : "success-label");
    }

    public void agregarEvento(String linea) {
        itemsLog.add(0, linea);
        if (itemsLog.size() > 150) {
            itemsLog.remove(itemsLog.size() - 1);
        }
    }

    public void actualizarEstado() {
        GestorPartida gestor = servidorTCP.getGestorPartida();
        boolean enCurso = gestor.isPartidaEnCurso();
        List<Integer> historial = gestor.getHistorialOrdenado();
        Set<Integer> conjunto = gestor.getHistorialBolitas();

        btnSacarBolita.setDisable(!enCurso || gestor.getBolitasRestantes() == 0);
        btnIniciar.setDisable(enCurso);
        comboModalidad.setDisable(enCurso);
        txtPrecio.setDisable(enCurso);

        lblEstadoPartida.setText(enCurso ? "EN CURSO | " + gestor.getModalidadActiva().name() : "En espera / Finalizada");
        lblTurno.setText("Turno " + historial.size() + " / 75");
        lblRestantes.setText("Restantes: " + (enCurso ? gestor.getBolitasRestantes() : (75 - historial.size())));

        Integer ultima = historial.isEmpty() ? null : historial.get(historial.size() - 1);
        circuloBolita.getStyleClass().removeAll("ball-idle", "ball-b", "ball-i", "ball-n", "ball-g", "ball-o");
        if (ultima == null) {
            lblLetraBolita.setText("-");
            lblNumeroBolita.setText("--");
            circuloBolita.getStyleClass().add("ball-idle");
        } else {
            lblLetraBolita.setText(ValidadorCarton.obtenerLetraBolita(ultima));
            lblNumeroBolita.setText(String.valueOf(ultima));
            circuloBolita.getStyleClass().add(ComponentesBingo.claseColorBolita(ultima));
            if (!ultima.equals(ultimaBolitaMostrada)) {
                ultimaBolitaMostrada = ultima;
                ComponentesBingo.animarPop(circuloBolita);
            }
        }

        // Últimas 6 bolitas
        stripRecientes.getChildren().clear();
        int desde = Math.max(0, historial.size() - 6);
        for (int i = historial.size() - 1; i >= desde; i--) {
            int n = historial.get(i);
            Label chip = new Label(ValidadorCarton.formatearBolita(n));
            chip.getStyleClass().addAll("ball-chip", ComponentesBingo.claseFondoColumna(n));
            stripRecientes.getChildren().add(chip);
        }

        // Tablero maestro
        tableroMaestro.actualizar(conjunto, ultima);

        // Jugadores conectados
        itemsJugadores.clear();
        for (Usuario u : servidorTCP.getUsuariosConectados()) {
            int cartones = gestor.contarCartonesUsuario(u.getId());
            itemsJugadores.add(String.format("%s (%s)  |  $%.2f  |  %d cartón(es)",
                    u.getNombre(), u.getId(), u.getSaldo(), cartones));
        }
    }
}
