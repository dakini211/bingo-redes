package com.bingo.cliente.ui;

import com.bingo.comun.modelo.TipoJuego;
import javafx.animation.ScaleTransition;
import javafx.geometry.Pos;
import javafx.scene.Node;
import javafx.scene.layout.GridPane;
import javafx.scene.layout.Region;
import javafx.util.Duration;

/**
 * Utilidades visuales reutilizables para la interfaz del Cliente Jugador.
 */
public final class ComponentesCliente {

    private ComponentesCliente() {
    }

    /**
     * Construye una miniatura visual 5x5 que representa el patrón ganador de la modalidad activa.
     */
    public static GridPane crearVistaPatron(TipoJuego modalidad, boolean grande) {
        GridPane grid = new GridPane();
        grid.setHgap(grande ? 3 : 2);
        grid.setVgap(grande ? 3 : 2);
        grid.setAlignment(Pos.CENTER);

        String baseClass = grande ? "pattern-cell-lg" : "pattern-cell";
        String activeClass = grande ? "pattern-cell-lg-active" : "pattern-cell-active";

        for (int f = 0; f < 5; f++) {
            for (int c = 0; c < 5; c++) {
                Region celda = new Region();
                celda.getStyleClass().add(baseClass);
                if (esCeldaActivaEnPatron(modalidad, f, c)) {
                    celda.getStyleClass().add(activeClass);
                }
                grid.add(celda, c, f);
            }
        }
        return grid;
    }

    private static boolean esCeldaActivaEnPatron(TipoJuego modalidad, int f, int c) {
        if (modalidad == null) return false;
        return switch (modalidad) {
            case LINEA_HORIZONTAL -> f == 2;
            case LINEA_VERTICAL -> c == 2;
            case DIAGONAL -> f == c;
            case CUATRO_ESQUINAS -> (f == 0 || f == 4) && (c == 0 || c == 4);
            case CARTON_LLENO -> true;
        };
    }

    public static String claseColorBolita(int numero) {
        if (numero >= 1 && numero <= 15) return "ball-b";
        if (numero >= 16 && numero <= 30) return "ball-i";
        if (numero >= 31 && numero <= 45) return "ball-n";
        if (numero >= 46 && numero <= 60) return "ball-g";
        if (numero >= 61 && numero <= 75) return "ball-o";
        return "ball-idle";
    }

    public static String claseFondoColumna(int numero) {
        if (numero >= 1 && numero <= 15) return "col-b-bg";
        if (numero >= 16 && numero <= 30) return "col-i-bg";
        if (numero >= 31 && numero <= 45) return "col-n-bg";
        if (numero >= 46 && numero <= 60) return "col-g-bg";
        if (numero >= 61 && numero <= 75) return "col-o-bg";
        return "";
    }

    public static void animarPop(Node nodo) {
        ScaleTransition st = new ScaleTransition(Duration.millis(220), nodo);
        st.setFromX(0.74);
        st.setFromY(0.74);
        st.setToX(1.0);
        st.setToY(1.0);
        st.play();
    }
}
