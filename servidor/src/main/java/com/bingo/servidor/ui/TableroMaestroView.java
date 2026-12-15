package com.bingo.servidor.ui;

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
 * Tablero Maestro de las 75 bolitas (5 filas B-I-N-G-O x 15 columnas).
 */
public class TableroMaestroView extends VBox {

    private static final String[] LETRAS = {"B", "I", "N", "G", "O"};
    private static final String[] CLASES_COLOR = {"col-b-bg", "col-i-bg", "col-n-bg", "col-g-bg", "col-o-bg"};

    private final Map<Integer, Label> celdas = new HashMap<>(75);
    private final Label lblConteo = new Label("0 / 75 cantadas");

    public TableroMaestroView() {
        getStyleClass().add("card");
        setSpacing(10);

        Label titulo = new Label("Tablero Maestro (1 - 75)");
        titulo.getStyleClass().add("section-title");
        lblConteo.getStyleClass().add("muted-label");

        HBox cabecera = new HBox(10, titulo, lblConteo);
        cabecera.setAlignment(Pos.CENTER_LEFT);
        HBox.setHgrow(titulo, Priority.ALWAYS);
        titulo.setMaxWidth(Double.MAX_VALUE);

        GridPane grid = new GridPane();
        grid.setHgap(5);
        grid.setVgap(5);
        grid.setAlignment(Pos.CENTER);

        for (int fila = 0; fila < 5; fila++) {
            Label header = new Label(LETRAS[fila]);
            header.getStyleClass().addAll("board-header", CLASES_COLOR[fila]);
            grid.add(header, 0, fila);

            for (int col = 1; col <= 15; col++) {
                int numero = fila * 15 + col;
                Label celda = new Label(String.valueOf(numero));
                celda.getStyleClass().add("board-cell");
                celdas.put(numero, celda);
                grid.add(celda, col, fila);
            }
        }

        getChildren().addAll(cabecera, grid);
    }

    public void actualizar(Set<Integer> bolitasCantadas, Integer ultimaBolita) {
        int total = bolitasCantadas == null ? 0 : bolitasCantadas.size();
        lblConteo.setText(total + " / 75 cantadas");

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
