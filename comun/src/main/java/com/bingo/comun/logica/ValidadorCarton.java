package com.bingo.comun.logica;

import com.bingo.comun.modelo.Carton;
import com.bingo.comun.modelo.TipoJuego;

import java.util.Set;

/**
 * Validador compartido de cartones de Bingo 5x5 para servidor y cliente.
 * Evalúa si un cartón cumple con la modalidad activa y cuántas casillas
 * faltan como mínimo para cantar Bingo.
 */
public final class ValidadorCarton {

    private static final int TAMANO = 5;

    private ValidadorCarton() {
    }

    /**
     * Comprueba si el cartón cumple con la condición de victoria.
     *
     * @param carton          cartón a evaluar.
     * @param bolitasCantadas conjunto de bolitas que ya salieron del biombo.
     * @param modalidad       modalidad de juego activa.
     * @return true si el cartón es ganador válido; false en caso contrario.
     */
    public static boolean esGanador(Carton carton, Set<Integer> bolitasCantadas, TipoJuego modalidad) {
        return faltantesParaGanar(carton, bolitasCantadas, modalidad) == 0;
    }

    /**
     * Calcula el mínimo de números aún no cantados necesarios para ganar
     * en este cartón según la modalidad activa.
     *
     * @param carton          cartón a evaluar.
     * @param bolitasCantadas conjunto de bolitas que ya salieron del biombo.
     * @param modalidad       modalidad de juego activa.
     * @return 0 si ya ganó, o el mínimo de números faltantes (> 0); Integer.MAX_VALUE si los argumentos son inválidos.
     */
    public static int faltantesParaGanar(Carton carton, Set<Integer> bolitasCantadas, TipoJuego modalidad) {
        if (carton == null || carton.getNumeros() == null || bolitasCantadas == null || modalidad == null) {
            return Integer.MAX_VALUE;
        }

        int[][] numeros = carton.getNumeros();
        if (numeros.length < TAMANO) {
            return Integer.MAX_VALUE;
        }

        return switch (modalidad) {
            case LINEA_HORIZONTAL -> faltantesLineaHorizontal(numeros, bolitasCantadas);
            case LINEA_VERTICAL -> faltantesLineaVertical(numeros, bolitasCantadas);
            case DIAGONAL -> faltantesDiagonal(numeros, bolitasCantadas);
            case CUATRO_ESQUINAS -> faltantesCuatroEsquinas(numeros, bolitasCantadas);
            case CARTON_LLENO -> faltantesCartonLleno(numeros, bolitasCantadas);
        };
    }

    /**
     * Devuelve la letra B-I-N-G-O correspondiente a una bolita (1-75).
     */
    public static String obtenerLetraBolita(int numero) {
        if (numero >= 1 && numero <= 15) return "B";
        if (numero >= 16 && numero <= 30) return "I";
        if (numero >= 31 && numero <= 45) return "N";
        if (numero >= 46 && numero <= 60) return "G";
        if (numero >= 61 && numero <= 75) return "O";
        return "?";
    }

    /**
     * Formatea una bolita como "B-12", "G-54", etc.
     */
    public static String formatearBolita(int numero) {
        return obtenerLetraBolita(numero) + "-" + numero;
    }

    private static boolean casillaValida(int numero, Set<Integer> bolitasCantadas) {
        return numero == 0 || bolitasCantadas.contains(numero);
    }

    private static int faltantesLineaHorizontal(int[][] numeros, Set<Integer> bolitasCantadas) {
        int minimo = Integer.MAX_VALUE;
        for (int f = 0; f < TAMANO; f++) {
            int faltan = 0;
            for (int c = 0; c < TAMANO; c++) {
                if (!casillaValida(numeros[f][c], bolitasCantadas)) {
                    faltan++;
                }
            }
            if (faltan < minimo) {
                minimo = faltan;
            }
        }
        return minimo;
    }

    private static int faltantesLineaVertical(int[][] numeros, Set<Integer> bolitasCantadas) {
        int minimo = Integer.MAX_VALUE;
        for (int c = 0; c < TAMANO; c++) {
            int faltan = 0;
            for (int f = 0; f < TAMANO; f++) {
                if (!casillaValida(numeros[f][c], bolitasCantadas)) {
                    faltan++;
                }
            }
            if (faltan < minimo) {
                minimo = faltan;
            }
        }
        return minimo;
    }

    private static int faltantesDiagonal(int[][] numeros, Set<Integer> bolitasCantadas) {
        int faltanPrincipal = 0;
        int faltanSecundaria = 0;
        for (int i = 0; i < TAMANO; i++) {
            if (!casillaValida(numeros[i][i], bolitasCantadas)) {
                faltanPrincipal++;
            }
            if (!casillaValida(numeros[i][TAMANO - 1 - i], bolitasCantadas)) {
                faltanSecundaria++;
            }
        }
        return Math.min(faltanPrincipal, faltanSecundaria);
    }

    private static int faltantesCuatroEsquinas(int[][] numeros, Set<Integer> bolitasCantadas) {
        int faltan = 0;
        if (!casillaValida(numeros[0][0], bolitasCantadas)) faltan++;
        if (!casillaValida(numeros[0][TAMANO - 1], bolitasCantadas)) faltan++;
        if (!casillaValida(numeros[TAMANO - 1][0], bolitasCantadas)) faltan++;
        if (!casillaValida(numeros[TAMANO - 1][TAMANO - 1], bolitasCantadas)) faltan++;
        return faltan;
    }

    private static int faltantesCartonLleno(int[][] numeros, Set<Integer> bolitasCantadas) {
        int faltan = 0;
        for (int f = 0; f < TAMANO; f++) {
            for (int c = 0; c < TAMANO; c++) {
                if (!casillaValida(numeros[f][c], bolitasCantadas)) {
                    faltan++;
                }
            }
        }
        return faltan;
    }
}
