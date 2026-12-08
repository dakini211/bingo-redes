package com.bingo.servidor.logica;

import com.bingo.comun.modelo.Carton;
import com.bingo.comun.modelo.TipoJuego;

import java.util.Set;

/**
 * Valida en el servidor si un cartón realmente ganó la partida,
 * contrastando sus números contra el historial oficial de bolitas cantadas
 * y la modalidad de juego activa.
 */
public class ValidadorBingo {

    private static final int TAMANO = 5;

    /**
     * Comprueba si el cartón cumple con la condición de victoria.
     *
     * @param carton           cartón obtenido desde el servidor por su serial.
     * @param bolitasCantadas  conjunto de bolitas que ya salieron del biombo.
     * @param modalidad        modalidad de juego activa.
     * @return true si el cartón es ganador válido; false en caso contrario.
     */
    public static boolean esGanador(Carton carton, Set<Integer> bolitasCantadas, TipoJuego modalidad) {
        if (carton == null || carton.getNumeros() == null || bolitasCantadas == null || modalidad == null) {
            return false;
        }

        int[][] numeros = carton.getNumeros();

        return switch (modalidad) {
            case LINEA_HORIZONTAL -> validarLineaHorizontal(numeros, bolitasCantadas);
            case LINEA_VERTICAL -> validarLineaVertical(numeros, bolitasCantadas);
            case DIAGONAL -> validarDiagonal(numeros, bolitasCantadas);
            case CUATRO_ESQUINAS -> validarCuatroEsquinas(numeros, bolitasCantadas);
            case CARTON_LLENO -> validarCartonLleno(numeros, bolitasCantadas);
        };
    }

    /**
     * Verifica si una casilla es válida (espacio libre central = 0 o bolita ya cantada).
     */
    private static boolean casillaValida(int numero, Set<Integer> bolitasCantadas) {
        return numero == 0 || bolitasCantadas.contains(numero);
    }

    private static boolean validarLineaHorizontal(int[][] numeros, Set<Integer> bolitasCantadas) {
        for (int f = 0; f < TAMANO; f++) {
            boolean filaCompleta = true;
            for (int c = 0; c < TAMANO; c++) {
                if (!casillaValida(numeros[f][c], bolitasCantadas)) {
                    filaCompleta = false;
                    break;
                }
            }
            if (filaCompleta) return true;
        }
        return false;
    }

    private static boolean validarLineaVertical(int[][] numeros, Set<Integer> bolitasCantadas) {
        for (int c = 0; c < TAMANO; c++) {
            boolean columnaCompleta = true;
            for (int f = 0; f < TAMANO; f++) {
                if (!casillaValida(numeros[f][c], bolitasCantadas)) {
                    columnaCompleta = false;
                    break;
                }
            }
            if (columnaCompleta) return true;
        }
        return false;
    }

    private static boolean validarDiagonal(int[][] numeros, Set<Integer> bolitasCantadas) {
        boolean principal = true;
        boolean secundaria = true;
        for (int i = 0; i < TAMANO; i++) {
            if (!casillaValida(numeros[i][i], bolitasCantadas)) {
                principal = false;
            }
            if (!casillaValida(numeros[i][TAMANO - 1 - i], bolitasCantadas)) {
                secundaria = false;
            }
        }
        return principal || secundaria;
    }

    private static boolean validarCuatroEsquinas(int[][] numeros, Set<Integer> bolitasCantadas) {
        return casillaValida(numeros[0][0], bolitasCantadas)
                && casillaValida(numeros[0][TAMANO - 1], bolitasCantadas)
                && casillaValida(numeros[TAMANO - 1][0], bolitasCantadas)
                && casillaValida(numeros[TAMANO - 1][TAMANO - 1], bolitasCantadas);
    }

    private static boolean validarCartonLleno(int[][] numeros, Set<Integer> bolitasCantadas) {
        for (int f = 0; f < TAMANO; f++) {
            for (int c = 0; c < TAMANO; c++) {
                if (!casillaValida(numeros[f][c], bolitasCantadas)) {
                    return false;
                }
            }
        }
        return true;
    }
}
