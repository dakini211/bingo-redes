package com.bingo.cliente.ui;

import com.bingo.cliente.red.ClienteTCP;
import com.bingo.comun.logica.ValidadorCarton;
import com.bingo.comun.modelo.Carton;
import com.bingo.comun.modelo.TipoJuego;
import com.bingo.comun.modelo.Usuario;
import com.google.gson.JsonObject;
import javafx.animation.KeyFrame;
import javafx.animation.Timeline;
import javafx.geometry.Insets;
import javafx.geometry.Pos;
import javafx.scene.control.*;
import javafx.scene.layout.*;
import javafx.util.Duration;

import java.util.*;

/**
 * Arena principal del Jugador: compra de cartones (1-4), grilla de cartones activos,
 * recordatorio visual de modalidad, biombo + tablero 1-75, temporizadores de 10s
 * (auto-marcado y auto-bingo) y overlay de celebración de ganador.
 */
public class ArenaJugadorView extends StackPane {

    private static final int MAX_CARTONES = 4;
    private static final int DURACION_TIMER_MS = 10_000;
    private static final int TICK_MS = 100;

    private final ClienteTCP clienteTCP;
    private final Usuario usuario;
    private final Runnable alDesconectarManual;

    // Estado de partida
    private final List<CartonView> cartonesActivos = new ArrayList<>();
    private final List<Integer> historialOrdenado = new ArrayList<>();
    private final Set<Integer> bolitasCantadas = new HashSet<>();
    private TipoJuego modalidadActiva = null;
    private boolean partidaEnCurso = false;
    private int cantidadSeleccionada = 1;
    private boolean limpiarCartonesEnProximaCompraOInicio = false;

    // Barra superior de telemetria
    private final Label lblSaldoValor = new Label();
    private final Label lblModalidadTexto = new Label("Esperando modalidad...");
    private final StackPane iconoModalidad = new StackPane();

    // Compra
    private final List<Button> botonesCantidad = new ArrayList<>();
    private final Button btnComprar = new Button("Comprar Cartones");
    private final Label lblEstadoCompra = new Label("Selecciona de 1 a 4 cartones para participar en la ronda.");

    // Centro: banners de temporizadores + grilla de cartones + botón cantar bingo
    private final VBox bannerAutoMark = new VBox(5);
    private final Label lblAutoMark = new Label();
    private final ProgressBar barraAutoMark = new ProgressBar(1.0);

    private final VBox bannerAutoBingo = new VBox(5);
    private final Label lblAutoBingo = new Label();
    private final ProgressBar barraAutoBingo = new ProgressBar(1.0);

    private final FlowPane contenedorCartones = new FlowPane(16, 16);
    private final Label lblPlaceholderCartones = new Label("Aún no tienes cartones en esta ronda.\nCompra entre 1 y 4 cartones para comenzar.");
    private final Button btnCantarBingo = new Button("¡CANTAR BINGO!");
    private final Label lblToast = new Label();

    // Rail derecho: bolita actual + últimas 6 + tablero 1-75
    private final VBox circuloBolita = new VBox(2);
    private final Label lblLetraBolita = new Label("-");
    private final Label lblNumeroBolita = new Label("--");
    private final Label lblTurno = new Label("Turno 0 / 75");
    private final HBox stripRecientes = new HBox(6);
    private final TableroJugadorView tableroJugador = new TableroJugadorView();

    // Overlay de ganador
    private final StackPane overlayGanador = new StackPane();
    private final Label lblGanadorNombre = new Label();
    private final Label lblGanadorDetalles = new Label();
    private final Label lblGanadorPremio = new Label();

    // Temporizadores de 10 segundos
    private final Map<Integer, AutoMarkTarea> tareasAutoMark = new LinkedHashMap<>();
    private Timeline timelineAutoBingo;
    private int restanteAutoBingoMs = 0;
    private String serialGanadorDetectado = null;

    private static class AutoMarkTarea {
        final int numero;
        int restanteMs;
        Timeline timeline;

        AutoMarkTarea(int numero, int restanteMs) {
            this.numero = numero;
            this.restanteMs = restanteMs;
        }
    }

    public ArenaJugadorView(ClienteTCP clienteTCP, Usuario usuario, Runnable alDesconectarManual) {
        this.clienteTCP = clienteTCP;
        this.usuario = usuario;
        this.alDesconectarManual = alDesconectarManual;

        BorderPane layout = new BorderPane();
        layout.setTop(crearNavbar());
        layout.setCenter(crearCentro());
        layout.setRight(crearRailDerecho());

        construirOverlayGanador();
        getChildren().addAll(layout, overlayGanador);

        actualizarSaldo(usuario.getSaldo());
        actualizarControlesCompra();
        actualizarEstadoBotonBingo();
    }

    private HBox crearNavbar() {
        HBox nav = new HBox(16);
        nav.getStyleClass().add("navbar");
        nav.setAlignment(Pos.CENTER_LEFT);

        Label brand = new Label("BINGO EN RED");
        brand.getStyleClass().add("brand-title");

        // Bloque de jugador autenticado
        Label lblJugador = new Label(usuario.getNombre() + " (" + usuario.getId() + ")");
        lblJugador.getStyleClass().add("nav-kpi-value");
        VBox kpiJugador = crearBloqueKpi("JUGADOR", lblJugador);

        // Bloque de saldo disponible
        lblSaldoValor.getStyleClass().add("nav-kpi-value-gold");
        VBox kpiSaldo = crearBloqueKpi("SALDO", lblSaldoValor);

        // Bloque de modalidad activa con vista previa 5x5
        iconoModalidad.setMinSize(44, 44);
        iconoModalidad.setMaxSize(44, 44);
        iconoModalidad.getStyleClass().add("nav-pattern-box");
        iconoModalidad.getChildren().setAll(ComponentesCliente.crearVistaPatron(null, false));

        lblModalidadTexto.getStyleClass().add("nav-kpi-value");
        VBox modTextos = crearBloqueKpi("MODALIDAD ACTIVA", lblModalidadTexto);

        HBox bloqueModalidad = new HBox(10, iconoModalidad, modTextos);
        bloqueModalidad.setAlignment(Pos.CENTER_LEFT);

        Region spacer = new Region();
        HBox.setHgrow(spacer, Priority.ALWAYS);

        Button btnDesconectar = new Button("Desconectar");
        btnDesconectar.getStyleClass().add("btn-nav-exit");
        btnDesconectar.setOnAction(e -> {
            cancelarTodosLosTemporizadores();
            if (alDesconectarManual != null) {
                alDesconectarManual.run();
            }
        });

        nav.getChildren().addAll(
                brand,
                crearDivisorNav(), kpiJugador,
                crearDivisorNav(), kpiSaldo,
                crearDivisorNav(), bloqueModalidad,
                spacer,
                btnDesconectar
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

    private VBox crearCentro() {
        VBox centro = new VBox(12);
        centro.setPadding(new Insets(16, 12, 16, 16));

        // Panel de compra
        HBox panelCompra = crearPanelCompra();

        // Banners de temporizadores (ocultos por defecto)
        bannerAutoMark.getStyleClass().add("timer-banner-mark");
        lblAutoMark.setStyle("-fx-font-weight: bold; -fx-text-fill: #38BDF8;");
        barraAutoMark.setMaxWidth(Double.MAX_VALUE);
        bannerAutoMark.getChildren().addAll(lblAutoMark, barraAutoMark);
        bannerAutoMark.setVisible(false);
        bannerAutoMark.setManaged(false);

        bannerAutoBingo.getStyleClass().add("timer-banner-bingo");
        lblAutoBingo.setStyle("-fx-font-weight: bold; -fx-text-fill: #FDA4AF; -fx-font-size: 13px;");
        barraAutoBingo.getStyleClass().add("progress-bar-bingo");
        barraAutoBingo.setMaxWidth(Double.MAX_VALUE);
        bannerAutoBingo.getChildren().addAll(lblAutoBingo, barraAutoBingo);
        bannerAutoBingo.setVisible(false);
        bannerAutoBingo.setManaged(false);

        // Contenedor de cartones
        contenedorCartones.setAlignment(Pos.CENTER);
        contenedorCartones.setPadding(new Insets(8));
        lblPlaceholderCartones.getStyleClass().add("muted-label");
        lblPlaceholderCartones.setStyle("-fx-font-size: 14px; -fx-text-alignment: center;");
        contenedorCartones.getChildren().add(lblPlaceholderCartones);

        ScrollPane scrollCartones = new ScrollPane(contenedorCartones);
        scrollCartones.setFitToWidth(true);
        scrollCartones.setHbarPolicy(ScrollPane.ScrollBarPolicy.NEVER);
        VBox.setVgrow(scrollCartones, Priority.ALWAYS);

        // Barra inferior: toast + botón Cantar Bingo
        lblToast.getStyleClass().add("muted-label");
        lblToast.setWrapText(true);
        HBox.setHgrow(lblToast, Priority.ALWAYS);
        lblToast.setMaxWidth(Double.MAX_VALUE);

        btnCantarBingo.getStyleClass().add("btn-bingo");
        btnCantarBingo.setMinWidth(210);
        btnCantarBingo.setOnAction(e -> cantarBingoManual());

        HBox barraInferior = new HBox(14, lblToast, btnCantarBingo);
        barraInferior.setAlignment(Pos.CENTER_LEFT);
        barraInferior.getStyleClass().add("card-compact");

        centro.getChildren().addAll(panelCompra, bannerAutoMark, bannerAutoBingo, scrollCartones, barraInferior);
        return centro;
    }

    private HBox crearPanelCompra() {
        HBox card = new HBox(12);
        card.getStyleClass().add("card-compact");
        card.setAlignment(Pos.CENTER_LEFT);

        Label lblTitulo = new Label("Cartones:");
        lblTitulo.getStyleClass().add("field-label");

        HBox selector = new HBox(6);
        selector.setAlignment(Pos.CENTER_LEFT);
        for (int i = 1; i <= MAX_CARTONES; i++) {
            final int cant = i;
            Button btn = new Button(String.valueOf(cant));
            btn.getStyleClass().add(cant == 1 ? "btn-qty-selected" : "btn-qty");
            btn.setOnAction(e -> seleccionarCantidad(cant));
            botonesCantidad.add(btn);
            selector.getChildren().add(btn);
        }

        btnComprar.getStyleClass().add("btn-primary");
        btnComprar.setOnAction(e -> {
            if (limpiarCartonesEnProximaCompraOInicio) {
                limpiarCartonesActivos();
                limpiarCartonesEnProximaCompraOInicio = false;
            }
            clienteTCP.enviarCompraCartones(cantidadSeleccionada);
        });

        lblEstadoCompra.getStyleClass().add("muted-label");
        lblEstadoCompra.setWrapText(true);
        HBox.setHgrow(lblEstadoCompra, Priority.ALWAYS);

        card.getChildren().addAll(lblTitulo, selector, btnComprar, lblEstadoCompra);
        return card;
    }

    private VBox crearRailDerecho() {
        VBox rail = new VBox(14);
        rail.setPadding(new Insets(16, 16, 16, 8));
        rail.setPrefWidth(440);
        rail.setMinWidth(420);
        rail.setMaxWidth(460);

        // Tarjeta Bolita Actual
        VBox cardBolita = new VBox(10);
        cardBolita.getStyleClass().add("card");

        Label titulo = new Label("Bolita Actual");
        titulo.getStyleClass().add("section-title");
        lblTurno.getStyleClass().add("muted-label");

        HBox header = new HBox(8, titulo, lblTurno);
        header.setAlignment(Pos.CENTER_LEFT);
        HBox.setHgrow(titulo, Priority.ALWAYS);
        titulo.setMaxWidth(Double.MAX_VALUE);

        lblLetraBolita.getStyleClass().add("ball-letter");
        lblNumeroBolita.getStyleClass().add("ball-number");
        circuloBolita.getChildren().addAll(lblLetraBolita, lblNumeroBolita);
        circuloBolita.getStyleClass().addAll("ball-hero", "ball-idle");

        Label lblRecientes = new Label("Últimas 6 bolitas");
        lblRecientes.getStyleClass().add("muted-label");
        stripRecientes.setAlignment(Pos.CENTER_LEFT);
        stripRecientes.setMinHeight(30);

        VBox derechaBolita = new VBox(8, lblRecientes, stripRecientes);
        derechaBolita.setAlignment(Pos.CENTER_LEFT);
        HBox.setHgrow(derechaBolita, Priority.ALWAYS);

        HBox filaBolita = new HBox(16, circuloBolita, derechaBolita);
        filaBolita.setAlignment(Pos.CENTER_LEFT);

        cardBolita.getChildren().addAll(header, filaBolita);

        rail.getChildren().addAll(cardBolita, tableroJugador);
        return rail;
    }

    private void construirOverlayGanador() {
        overlayGanador.getStyleClass().add("overlay-backdrop");
        overlayGanador.setVisible(false);
        overlayGanador.setManaged(false);

        VBox modal = new VBox(12);
        modal.getStyleClass().add("winner-modal");
        modal.setMaxWidth(440);
        modal.setMaxHeight(320);
        modal.setAlignment(Pos.CENTER);

        Label insignia = new Label("★ ¡TENEMOS GANADOR! ★");
        insignia.setStyle("-fx-font-size: 14px; -fx-font-weight: bold; -fx-text-fill: #FBBF24;");

        lblGanadorNombre.setStyle("-fx-font-size: 26px; -fx-font-weight: bold; -fx-text-fill: #F8FAFC;");
        lblGanadorDetalles.setStyle("-fx-font-size: 13px; -fx-text-fill: #CBD5E1; -fx-text-alignment: center;");
        lblGanadorDetalles.setWrapText(true);

        lblGanadorPremio.setStyle("-fx-font-size: 28px; -fx-font-weight: bold; -fx-text-fill: #10B981;");

        Button btnContinuar = new Button("Continuar");
        btnContinuar.getStyleClass().add("btn-primary");
        btnContinuar.setMinWidth(160);
        btnContinuar.setOnAction(e -> {
            overlayGanador.setVisible(false);
            overlayGanador.setManaged(false);
        });

        modal.getChildren().addAll(insignia, lblGanadorNombre, lblGanadorDetalles, lblGanadorPremio, btnContinuar);
        overlayGanador.getChildren().add(modal);
    }

    private void seleccionarCantidad(int cant) {
        this.cantidadSeleccionada = cant;
        for (int i = 0; i < botonesCantidad.size(); i++) {
            Button b = botonesCantidad.get(i);
            b.getStyleClass().removeAll("btn-qty", "btn-qty-selected");
            b.getStyleClass().add((i + 1) == cant ? "btn-qty-selected" : "btn-qty");
        }
    }

    // Eventos recibidos del servidor

    public void actualizarSaldo(double nuevoSaldo) {
        usuario.setSaldo(nuevoSaldo);
        lblSaldoValor.setText(String.format("$%.2f", nuevoSaldo));
    }

    public void alRecibirCartones(List<Carton> nuevos) {
        if (nuevos == null || nuevos.isEmpty()) return;
        if (limpiarCartonesEnProximaCompraOInicio) {
            limpiarCartonesActivos();
            limpiarCartonesEnProximaCompraOInicio = false;
        }
        if (cartonesActivos.isEmpty()) {
            contenedorCartones.getChildren().clear();
        }
        for (Carton c : nuevos) {
            CartonView cv = new CartonView(c, this::alClicCeldaCarton);
            cartonesActivos.add(cv);
            contenedorCartones.getChildren().add(cv);
            ComponentesCliente.animarPop(cv);
        }
        actualizarControlesCompra();
        mostrarToast("Recibiste " + nuevos.size() + " cartón(es). ¡Buena suerte!", false);
    }

    public void alIniciarJuego(TipoJuego modalidad) {
        cancelarTodosLosTemporizadores();
        overlayGanador.setVisible(false);
        overlayGanador.setManaged(false);

        if (limpiarCartonesEnProximaCompraOInicio) {
            limpiarCartonesActivos();
            limpiarCartonesEnProximaCompraOInicio = false;
        }

        this.modalidadActiva = modalidad;
        this.partidaEnCurso = true;
        this.historialOrdenado.clear();
        this.bolitasCantadas.clear();
        this.serialGanadorDetectado = null;

        // Actualizar indicador de modalidad y miniatura 5x5
        lblModalidadTexto.setText(modalidad.getDescripcion());
        iconoModalidad.getChildren().setAll(ComponentesCliente.crearVistaPatron(modalidad, false));

        // Reiniciar bolita y tablero
        actualizarHeroBolita(null);
        tableroJugador.actualizar(bolitasCantadas, null);

        for (CartonView cv : cartonesActivos) {
            cv.actualizarEstadoVictoria(bolitasCantadas, modalidadActiva, true);
        }

        actualizarControlesCompra();
        actualizarEstadoBotonBingo();
        mostrarToast("¡La partida ha comenzado! Modalidad: " + modalidad.getDescripcion(), false);
    }

    public void alRecibirBolita(int turno, int numero) {
        bolitasCantadas.add(numero);
        historialOrdenado.add(numero);

        lblTurno.setText("Turno " + turno + " / 75");
        actualizarHeroBolita(numero);
        tableroJugador.actualizar(bolitasCantadas, numero);

        // Verificar si algún cartón activo tiene este número sin marcar -> iniciar timer 10s
        boolean encontradoSinMarcar = false;
        for (CartonView cv : cartonesActivos) {
            if (cv.marcarPendiente(numero)) {
                encontradoSinMarcar = true;
            }
            cv.actualizarEstadoVictoria(bolitasCantadas, modalidadActiva, partidaEnCurso);
        }

        if (encontradoSinMarcar) {
            iniciarAutoMarkParaNumero(numero);
        }

        // Verificar si algún cartón ya completó la condición de victoria -> iniciar timer 10s auto-bingo
        verificarVictoriaYProgramarAutoBingo();
        actualizarEstadoBotonBingo();
    }

    public void alRecibirGanador(JsonObject info) {
        cancelarTodosLosTemporizadores();
        this.partidaEnCurso = false;
        this.limpiarCartonesEnProximaCompraOInicio = true;

        String idGanador = info.has("id") ? info.get("id").getAsString() : "";
        String nombre = info.has("nombre") ? info.get("nombre").getAsString() : "Jugador";
        String serial = info.has("serial") ? info.get("serial").getAsString() : "-";
        double premio = info.has("premio") ? info.get("premio").getAsDouble() : 0.0;
        String mod = info.has("modalidad") ? info.get("modalidad").getAsString() : "";

        boolean soyYo = usuario.getId().equals(idGanador);
        lblGanadorNombre.setText(soyYo ? "¡FELICIDADES, GANASTE!" : nombre);
        lblGanadorDetalles.setText("Cartón ganador: #" + serial + "\nModalidad: " + mod);
        lblGanadorPremio.setText(String.format("+$%.2f", premio));

        overlayGanador.setVisible(true);
        overlayGanador.setManaged(true);
        ComponentesCliente.animarPop(overlayGanador.getChildren().get(0));

        actualizarControlesCompra();
        actualizarEstadoBotonBingo();
        mostrarToast("Partida finalizada. Ganador: " + nombre + " (#" + serial + ").", false);
    }

    public void alRecibirError(String mensaje) {
        if (mensaje != null && mensaje.contains("75 bolitas")) {
            cancelarTodosLosTemporizadores();
            this.partidaEnCurso = false;
            this.limpiarCartonesEnProximaCompraOInicio = true;
            actualizarControlesCompra();
            actualizarEstadoBotonBingo();
        }
        mostrarToast(mensaje != null ? mensaje : "Ocurrió un error.", true);
    }

    // Marcado manual y temporizadores de 10 segundos

    private void alClicCeldaCarton(CartonView cartonView, int numero) {
        if (!partidaEnCurso) {
            mostrarToast("La partida aún no ha iniciado.", true);
            return;
        }
        if (!bolitasCantadas.contains(numero)) {
            mostrarToast("El número " + ValidadorCarton.formatearBolita(numero) + " aún no ha salido del biombo.", true);
            return;
        }
        if (cartonView.marcarNumero(numero)) {
            // Si ya no queda ningún cartón con este número pendiente, cancelar su timer de 10s
            boolean aunPendienteEnAlgunCarton = cartonesActivos.stream()
                    .anyMatch(cv -> cv.tieneNumeroSinMarcar(numero));
            if (!aunPendienteEnAlgunCarton) {
                cancelarAutoMarkParaNumero(numero);
            }
            mostrarToast("Marcado " + ValidadorCarton.formatearBolita(numero) + " en cartón #" + cartonView.getSerial(), false);
        }
    }

    private void iniciarAutoMarkParaNumero(int numero) {
        if (tareasAutoMark.containsKey(numero)) return;

        AutoMarkTarea tarea = new AutoMarkTarea(numero, DURACION_TIMER_MS);
        Timeline tl = new Timeline(new KeyFrame(Duration.millis(TICK_MS), e -> {
            tarea.restanteMs -= TICK_MS;
            if (tarea.restanteMs <= 0) {
                cancelarAutoMarkParaNumero(numero);
                for (CartonView cv : cartonesActivos) {
                    cv.marcarNumero(numero);
                }
                mostrarToast("Auto-marcado automático: " + ValidadorCarton.formatearBolita(numero), false);
            } else {
                refrescarBannerAutoMark();
            }
        }));
        tl.setCycleCount(Timeline.INDEFINITE);
        tarea.timeline = tl;
        tareasAutoMark.put(numero, tarea);
        tl.play();
        refrescarBannerAutoMark();
    }

    private void cancelarAutoMarkParaNumero(int numero) {
        AutoMarkTarea tarea = tareasAutoMark.remove(numero);
        if (tarea != null && tarea.timeline != null) {
            tarea.timeline.stop();
        }
        refrescarBannerAutoMark();
    }

    private void refrescarBannerAutoMark() {
        if (tareasAutoMark.isEmpty()) {
            bannerAutoMark.setVisible(false);
            bannerAutoMark.setManaged(false);
            return;
        }
        AutoMarkTarea masUrgente = null;
        for (AutoMarkTarea t : tareasAutoMark.values()) {
            if (masUrgente == null || t.restanteMs < masUrgente.restanteMs) {
                masUrgente = t;
            }
        }
        if (masUrgente != null) {
            double segundos = Math.max(0.0, masUrgente.restanteMs / 1000.0);
            String extra = tareasAutoMark.size() > 1 ? " (+" + (tareasAutoMark.size() - 1) + " más)" : "";
            lblAutoMark.setText(String.format("Auto-marcado de [%s] en %.1fs...%s",
                    ValidadorCarton.formatearBolita(masUrgente.numero), segundos, extra));
            barraAutoMark.setProgress(Math.max(0.0, (double) masUrgente.restanteMs / DURACION_TIMER_MS));
            bannerAutoMark.setVisible(true);
            bannerAutoMark.setManaged(true);
        }
    }

    private void verificarVictoriaYProgramarAutoBingo() {
        if (!partidaEnCurso || modalidadActiva == null || serialGanadorDetectado != null) {
            return;
        }
        for (CartonView cv : cartonesActivos) {
            if (ValidadorCarton.esGanador(cv.getCarton(), bolitasCantadas, modalidadActiva)) {
                serialGanadorDetectado = cv.getSerial();
                iniciarAutoBingo(serialGanadorDetectado);
                break;
            }
        }
    }

    private void iniciarAutoBingo(String serial) {
        detenerAutoBingo();
        restanteAutoBingoMs = DURACION_TIMER_MS;

        bannerAutoBingo.setVisible(true);
        bannerAutoBingo.setManaged(true);
        actualizarTextoBannerAutoBingo(serial);

        timelineAutoBingo = new Timeline(new KeyFrame(Duration.millis(TICK_MS), e -> {
            restanteAutoBingoMs -= TICK_MS;
            if (restanteAutoBingoMs <= 0) {
                detenerAutoBingo();
                if (partidaEnCurso) {
                    clienteTCP.enviarCantarBingo(serial);
                    mostrarToast("¡BINGO cantado automáticamente para el cartón #" + serial + "!", false);
                }
            } else {
                actualizarTextoBannerAutoBingo(serial);
            }
        }));
        timelineAutoBingo.setCycleCount(Timeline.INDEFINITE);
        timelineAutoBingo.play();
    }

    private void actualizarTextoBannerAutoBingo(String serial) {
        double seg = Math.max(0.0, restanteAutoBingoMs / 1000.0);
        lblAutoBingo.setText(String.format("¡BINGO detectado en cartón #%s! Cantando automáticamente en %.1fs...", serial, seg));
        barraAutoBingo.setProgress(Math.max(0.0, (double) restanteAutoBingoMs / DURACION_TIMER_MS));
    }

    private void detenerAutoBingo() {
        if (timelineAutoBingo != null) {
            timelineAutoBingo.stop();
            timelineAutoBingo = null;
        }
        bannerAutoBingo.setVisible(false);
        bannerAutoBingo.setManaged(false);
    }

    private void cantarBingoManual() {
        if (!partidaEnCurso || cartonesActivos.isEmpty()) {
            mostrarToast("No hay partida activa o no tienes cartones.", true);
            return;
        }

        // Priorizar el cartón ganador detectado si existe
        String serialACantar = serialGanadorDetectado;
        if (serialACantar == null) {
            for (CartonView cv : cartonesActivos) {
                if (ValidadorCarton.esGanador(cv.getCarton(), bolitasCantadas, modalidadActiva)) {
                    serialACantar = cv.getSerial();
                    break;
                }
            }
        }
        if (serialACantar == null) {
            serialACantar = cartonesActivos.get(0).getSerial();
        }

        detenerAutoBingo();
        clienteTCP.enviarCantarBingo(serialACantar);
        mostrarToast("Cantando BINGO con cartón #" + serialACantar + "...", false);
    }

    public void cancelarTodosLosTemporizadores() {
        for (AutoMarkTarea t : tareasAutoMark.values()) {
            if (t.timeline != null) {
                t.timeline.stop();
            }
        }
        tareasAutoMark.clear();
        refrescarBannerAutoMark();
        detenerAutoBingo();
    }

    // Metodos auxiliares de interfaz

    private void limpiarCartonesActivos() {
        cartonesActivos.clear();
        contenedorCartones.getChildren().setAll(lblPlaceholderCartones);
        serialGanadorDetectado = null;
    }

    private void actualizarHeroBolita(Integer ultima) {
        circuloBolita.getStyleClass().removeAll("ball-idle", "ball-b", "ball-i", "ball-n", "ball-g", "ball-o");
        if (ultima == null) {
            lblLetraBolita.setText("-");
            lblNumeroBolita.setText("--");
            lblTurno.setText("Turno 0 / 75");
            circuloBolita.getStyleClass().add("ball-idle");
            stripRecientes.getChildren().clear();
            return;
        }

        lblLetraBolita.setText(ValidadorCarton.obtenerLetraBolita(ultima));
        lblNumeroBolita.setText(String.valueOf(ultima));
        circuloBolita.getStyleClass().add(ComponentesCliente.claseColorBolita(ultima));
        ComponentesCliente.animarPop(circuloBolita);

        stripRecientes.getChildren().clear();
        int desde = Math.max(0, historialOrdenado.size() - 6);
        for (int i = historialOrdenado.size() - 1; i >= desde; i--) {
            int n = historialOrdenado.get(i);
            Label chip = new Label(ValidadorCarton.formatearBolita(n));
            chip.getStyleClass().addAll("ball-chip", ComponentesCliente.claseFondoColumna(n));
            stripRecientes.getChildren().add(chip);
        }
    }

    private void actualizarControlesCompra() {
        int actuales = limpiarCartonesEnProximaCompraOInicio ? 0 : cartonesActivos.size();
        int disponibles = MAX_CARTONES - actuales;
        boolean puedeComprar = !partidaEnCurso && disponibles > 0;

        btnComprar.setDisable(!puedeComprar);
        for (int i = 0; i < botonesCantidad.size(); i++) {
            int cant = i + 1;
            botonesCantidad.get(i).setDisable(!puedeComprar || cant > disponibles);
        }
        if (disponibles > 0 && cantidadSeleccionada > disponibles) {
            seleccionarCantidad(disponibles);
        }

        if (partidaEnCurso) {
            lblEstadoCompra.setText("Partida en curso (" + actuales + "/4 cartones activos). Compras cerradas.");
        } else if (actuales >= MAX_CARTONES) {
            lblEstadoCompra.setText("Tienes 4/4 cartones activos. Esperando inicio de partida...");
        } else if (actuales > 0) {
            lblEstadoCompra.setText("Tienes " + actuales + "/4 cartones activos. Esperando inicio de partida...");
        } else {
            lblEstadoCompra.setText("Tienes 0/4 cartones. Compra entre 1 y 4 cartones para participar.");
        }
    }

    private void actualizarEstadoBotonBingo() {
        btnCantarBingo.setDisable(!partidaEnCurso || cartonesActivos.isEmpty());
        btnCantarBingo.getStyleClass().remove("btn-bingo-ready");
        if (partidaEnCurso && serialGanadorDetectado != null) {
            btnCantarBingo.getStyleClass().add("btn-bingo-ready");
            ComponentesCliente.animarPop(btnCantarBingo);
        }
    }

    private void mostrarToast(String texto, boolean esError) {
        lblToast.setText(texto);
        lblToast.getStyleClass().removeAll("muted-label", "error-label", "success-label");
        lblToast.getStyleClass().add(esError ? "error-label" : "success-label");
    }
}
