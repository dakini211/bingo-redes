package com.bingo.servidor.logica;

import com.bingo.comun.logica.ValidadorCarton;
import com.bingo.comun.modelo.Carton;
import com.bingo.comun.modelo.TipoJuego;

import java.util.Set;

/**
 * Valida en el servidor si un cartón realmente ganó la partida,
 * delegando en la lógica compartida de {@link ValidadorCarton}.
 */
public class ValidadorBingo {

    /**
     * Comprueba si el cartón cumple con la condición de victoria.
     *
     * @param carton           cartón obtenido desde el servidor por su serial.
     * @param bolitasCantadas  conjunto de bolitas que ya salieron del biombo.
     * @param modalidad        modalidad de juego activa.
     * @return true si el cartón es ganador válido; false en caso contrario.
     */
    public static boolean esGanador(Carton carton, Set<Integer> bolitasCantadas, TipoJuego modalidad) {
        return ValidadorCarton.esGanador(carton, bolitasCantadas, modalidad);
    }
}
