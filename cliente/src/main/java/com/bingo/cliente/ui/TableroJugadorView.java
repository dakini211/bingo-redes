package com.bingo.cliente.ui;

import javafx.geometry.Pos;
import javafx.scene.control.Label;
import javafx.scene.layout.GridPane;
import javafx.scene.layout.HBox;
import javafx.scene.layout.Priority;
import javafx.scene.layout.VBox;

import java.util.HashMap;
import java.util.Map;
import java.util.Set;

/**
 * Tablero compacto de bolitas cantadas (1 - 75) para el rail derecho del Jugador.
 */
public class TableroJugadorView extends VBox {

    private static final String[] LETRAS = {"B", "I", "N", "G", "O"};
    private static final String[] CLASES_COLOR = {"col-b-bg", "col-i-bg", "col-n-bg", "col-g-bg", "col-o-bg"};

    private final Map<Integer, Label> celdas = new HashMap<>(75);
    private final Label lblConteo = new Label("0 / 75");

    public TableroJugadorView() {
        getStyleClass().add("card");
        setSpacing(8);

        Label titulo = new Label("Tablero de Bolitas (1 - 75)");
        titulo.getStyleClass().add("section-title");
        lblConteo.getStyleClass().add("muted-label");

        HBox cabecera = new HBox(8, titulo, lblConteo);
        cabecera.setAlignment(Pos.CENTER_LEFT);
        HBox.setHgrow(titulo, Priority.ALWAYS);
        titulo.setMaxWidth(Double.MAX_VALUE);

        GridPane grid = new GridPane();
        grid.setHgap(3);
        grid.setVgap(4);
        grid.setAlignment(Pos.CENTER);

        for (int fila = 0; fila < 5; fila++) {
            Label header = new Label(LETRAS[fila]);
            header.getStyleClass().addAll("board-header-sm", CLASES_COLOR[fila]);
            grid.add(header, 0, fila);

            for (int col = 1; col <= 15; col++) {
                int numero = fila * 15 + col;
                Label celda = new Label(String.valueOf(numero));
                celda.getStyleClass().add("board-cell-sm");
                celdas.put(numero, celda);
                grid.add(celda, col, fila);
            }
        }

        getChildren().addAll(cabecera, grid);
    }

    public void actualizar(Set<Integer> bolitasCantadas, Integer ultimaBolita) {
        int total = bolitasCantadas == null ? 0 : bolitasCantadas.size();
        lblConteo.setText(total + " / 75");

        for (int n = 1; n <= 75; n++) {
            Label celda = celdas.get(n);
            celda.getStyleClass().removeAll("board-cell-called", "board-cell-latest");
            if (ultimaBolita != null && ultimaBolita == n) {
                celda.getStyleClass().add("board-cell-latest");
            } else if (bolitasCantadas != null && bolitasCantadas.contains(n)) {
                celda.getStyleClass().add("board-cell-called");
            }
        }
    }
}
