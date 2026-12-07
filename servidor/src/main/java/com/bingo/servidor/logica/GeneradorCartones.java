package com.bingo.servidor.logica;

import com.bingo.comun.modelo.Carton;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.UUID;

/**
 * Generador de cartones válidos de Bingo 5x5 con rangos estándar B-I-N-G-O
 * sin números repetidos y con serial único por cartón.
 */
public class GeneradorCartones {

    private static final int TAMANO = 5;
    private static final int CENTRO = 2;

    /**
     * Genera un nuevo cartón de Bingo 5x5 válido con serial único.
     * Rangos por columna:
     * B (col 0): 1-15, I (col 1): 16-30, N (col 2): 31-45 (centro = 0),
     * G (col 3): 46-60, O (col 4): 61-75.
     *
     * @return instancia de {@link Carton} lista para asignar a un jugador.
     */
    public static Carton generarCarton() {
        int[][] numeros = new int[TAMANO][TAMANO];

        for (int col = 0; col < TAMANO; col++) {
            int inicio = col * 15 + 1;
            int fin = inicio + 14;

            List<Integer> rango = new ArrayList<>();
            for (int n = inicio; n <= fin; n++) {
                rango.add(n);
            }
            Collections.shuffle(rango);

            for (int fila = 0; fila < TAMANO; fila++) {
                if (col == CENTRO && fila == CENTRO) {
                    numeros[fila][col] = 0; // Espacio libre central
                } else {
                    numeros[fila][col] = rango.get(fila);
                }
            }
        }

        String serial = generarSerialUnico();
        return new Carton(serial, numeros);
    }

    /**
     * Genera un identificador único corto en mayúsculas para el cartón.
     *
     * @return serial alfanumérico de 8 caracteres (ej. "A3F9C21B").
     */
    private static String generarSerialUnico() {
        return UUID.randomUUID().toString().substring(0, 8).toUpperCase();
    }
}
