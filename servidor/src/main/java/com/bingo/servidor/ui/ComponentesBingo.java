package com.bingo.servidor.ui;

import com.bingo.comun.modelo.TipoJuego;
import javafx.animation.ScaleTransition;
import javafx.geometry.Pos;
import javafx.scene.Node;
import javafx.scene.layout.GridPane;
import javafx.scene.layout.Region;
import javafx.util.Duration;

import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.NetworkInterface;
import java.util.Enumeration;

/**
 * Utilidades visuales y de red reutilizables para la interfaz del Servidor.
 */
public final class ComponentesBingo {

    private ComponentesBingo() {
    }

    /**
     * Construye una miniatura visual 5x5 que representa el patrón ganador de una modalidad.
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
        st.setFromX(0.72);
        st.setFromY(0.72);
        st.setToX(1.0);
        st.setToY(1.0);
        st.play();
    }

    /**
     * Detecta la dirección IPv4 LAN local (no loopback) de la máquina.
     */
    public static String detectarIpLan() {
        String candidata = null;
        try {
            Enumeration<NetworkInterface> interfaces = NetworkInterface.getNetworkInterfaces();
            while (interfaces != null && interfaces.hasMoreElements()) {
                NetworkInterface ni = interfaces.nextElement();
                if (!ni.isUp() || ni.isLoopback() || ni.isVirtual()) {
                    continue;
                }
                Enumeration<InetAddress> direcciones = ni.getInetAddresses();
                while (direcciones.hasMoreElements()) {
                    InetAddress addr = direcciones.nextElement();
                    if (addr instanceof Inet4Address && !addr.isLoopbackAddress()) {
                        String ip = addr.getHostAddress();
                        if (addr.isSiteLocalAddress()) {
                            return ip;
                        }
                        if (candidata == null) {
                            candidata = ip;
                        }
                    }
                }
            }
        } catch (Exception ignored) {
        }
        return candidata != null ? candidata : "127.0.0.1";
    }
}
