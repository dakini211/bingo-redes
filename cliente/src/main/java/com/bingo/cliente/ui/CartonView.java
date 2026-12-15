package com.bingo.cliente.ui;

import com.bingo.comun.logica.ValidadorCarton;
import com.bingo.comun.modelo.Carton;
import com.bingo.comun.modelo.TipoJuego;
import javafx.geometry.Pos;
import javafx.scene.control.Button;
import javafx.scene.control.Label;
import javafx.scene.layout.GridPane;
import javafx.scene.layout.HBox;
import javafx.scene.layout.Priority;
import javafx.scene.layout.VBox;

import java.util.HashMap;
import java.util.Map;
import java.util.Set;
import java.util.function.BiConsumer;

/**
 * Componente visual interactivo de un cartón de Bingo 5x5.
 */
public class CartonView extends VBox {

    private static final String[] LETRAS = {"B", "I", "N", "G", "O"};
    private static final String[] CLASES_COLOR = {"col-b-bg", "col-i-bg", "col-n-bg", "col-g-bg", "col-o-bg"};

    private final Carton carton;
    private final Label lblEstado = new Label("Listo");
    private final Map<Integer, Button> botonesPorNumero = new HashMap<>();
    private final Map<Integer, int[]> posicionPorNumero = new HashMap<>();

    public CartonView(Carton carton, BiConsumer<CartonView, Integer> alClicNumero) {
        this.carton = carton;
        if (carton.getMarcados() == null) {
            boolean[][] m = new boolean[5][5];
            m[2][2] = true;
            carton.setMarcados(m);
        }

        getStyleClass().add("bingo-card");
        setSpacing(8);
        setAlignment(Pos.CENTER);

        // Cabecera: serial + chip de estado
        Label lblSerial = new Label("#" + carton.getSerial());
        lblSerial.getStyleClass().add("bingo-serial-badge");

        lblEstado.getStyleClass().add("bingo-status-chip");

        HBox cabecera = new HBox(8, lblSerial, lblEstado);
        cabecera.setAlignment(Pos.CENTER_LEFT);
        HBox.setHgrow(lblSerial, Priority.NEVER);
        javafx.scene.layout.Region spacer = new javafx.scene.layout.Region();
        HBox.setHgrow(spacer, Priority.ALWAYS);
        cabecera.getChildren().setAll(lblSerial, spacer, lblEstado);

        // Grilla 5x5 con encabezados B-I-N-G-O
        GridPane grid = new GridPane();
        grid.setHgap(5);
        grid.setVgap(5);
        grid.setAlignment(Pos.CENTER);

        for (int c = 0; c < 5; c++) {
            Label colHeader = new Label(LETRAS[c]);
            colHeader.getStyleClass().addAll("bingo-col-header", CLASES_COLOR[c]);
            grid.add(colHeader, c, 0);
        }

        int[][] nums = carton.getNumeros();
        boolean[][] marcados = carton.getMarcados();

        for (int f = 0; f < 5; f++) {
            for (int c = 0; c < 5; c++) {
                int valor = nums[f][c];
                Button celda = new Button();
                celda.getStyleClass().add("bingo-cell");

                if (f == 2 && c == 2 || valor == 0) {
                    celda.setText("★");
                    celda.getStyleClass().add("bingo-cell-free");
                    celda.setFocusTraversable(false);
                    marcados[f][c] = true;
                } else {
                    celda.setText(String.valueOf(valor));
                    if (marcados[f][c]) {
                        celda.getStyleClass().add("bingo-cell-marked");
                    }
                    botonesPorNumero.put(valor, celda);
                    posicionPorNumero.put(valor, new int[]{f, c});
                    final int numeroFinal = valor;
                    celda.setOnAction(e -> {
                        if (alClicNumero != null) {
                            alClicNumero.accept(this, numeroFinal);
                        }
                    });
                }
                grid.add(celda, c, f + 1);
            }
        }

        getChildren().addAll(cabecera, grid);
    }

    public Carton getCarton() {
        return carton;
    }

    public String getSerial() {
        return carton.getSerial();
    }

    public boolean tieneNumeroSinMarcar(int numero) {
        int[] pos = posicionPorNumero.get(numero);
        if (pos == null) return false;
        return !carton.getMarcados()[pos[0]][pos[1]];
    }

    /**
     * Resalta la casilla como pendiente de marcado (cyan pulsante) si el cartón contiene el número y aún no está marcado.
     */
    public boolean marcarPendiente(int numero) {
        if (!tieneNumeroSinMarcar(numero)) return false;
        Button btn = botonesPorNumero.get(numero);
        if (btn != null && !btn.getStyleClass().contains("bingo-cell-pending")) {
            btn.getStyleClass().add("bingo-cell-pending");
            ComponentesCliente.animarPop(btn);
        }
        return true;
    }

    /**
     * Marca una casilla en verde esmeralda con animación de rebote.
     */
    public boolean marcarNumero(int numero) {
        int[] pos = posicionPorNumero.get(numero);
        if (pos == null) return false;
        if (carton.getMarcados()[pos[0]][pos[1]]) return false;

        carton.getMarcados()[pos[0]][pos[1]] = true;
        Button btn = botonesPorNumero.get(numero);
        if (btn != null) {
            btn.getStyleClass().remove("bingo-cell-pending");
            if (!btn.getStyleClass().contains("bingo-cell-marked")) {
                btn.getStyleClass().add("bingo-cell-marked");
            }
            ComponentesCliente.animarPop(btn);
        }
        return true;
    }

    /**
     * Actualiza el chip de progreso y el borde dorado cuando el cartón está listo para Bingo.
     */
    public void actualizarEstadoVictoria(Set<Integer> bolitasCantadas, TipoJuego modalidad, boolean partidaEnCurso) {
        getStyleClass().remove("bingo-card-ready");
        lblEstado.getStyleClass().removeAll("bingo-status-close", "bingo-status-ready");

        if (!partidaEnCurso || modalidad == null) {
            lblEstado.setText("En espera");
            return;
        }

        int faltantes = ValidadorCarton.faltantesParaGanar(carton, bolitasCantadas, modalidad);
        if (faltantes == 0) {
            lblEstado.setText("¡BINGO LISTO!");
            lblEstado.getStyleClass().add("bingo-status-ready");
            getStyleClass().add("bingo-card-ready");
        } else if (faltantes == 1) {
            lblEstado.setText("¡A 1 DE BINGO!");
            lblEstado.getStyleClass().add("bingo-status-close");
        } else {
            lblEstado.setText("Faltan " + faltantes);
        }
    }
}
