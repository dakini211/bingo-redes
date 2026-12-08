package com.bingo.servidor.logica;

import com.bingo.comun.modelo.Carton;
import com.bingo.comun.modelo.TipoJuego;

import java.util.*;

/**
 * Administra el estado de la partida de Bingo en el servidor:
 * biombo de 75 bolitas sin repetición, historial de bolitas cantadas,
 * modalidad activa y registro de cartones vendidos por serial.
 */
public class GestorPartida {

    private final List<Integer> biombo = new ArrayList<>();
    private final List<Integer> historialOrdenado = new ArrayList<>();
    private final Set<Integer> historialConjunto = new HashSet<>();
    private final Map<String, Carton> cartonesVendidos = new HashMap<>();

    private TipoJuego modalidadActiva = TipoJuego.CARTON_LLENO;
    private boolean partidaEnCurso = false;

    /**
     * Reinicia el biombo con las 75 bolitas barajadas, limpia el historial
     * y establece la modalidad de juego activa.
     *
     * @param modalidad modalidad de victoria para la partida.
     */
    public synchronized void iniciarPartida(TipoJuego modalidad) {
        biombo.clear();
        for (int i = 1; i <= 75; i++) {
            biombo.add(i);
        }
        Collections.shuffle(biombo);

        historialOrdenado.clear();
        historialConjunto.clear();
        this.modalidadActiva = modalidad;
        this.partidaEnCurso = true;
    }

    /**
     * Extrae la siguiente bolita del biombo sin repetición y la registra en el historial.
     *
     * @return número de la bolita (1-75), o -1 si ya salieron todas las bolitas o no hay partida.
     */
    public synchronized int sacarSiguienteBolita() {
        if (!partidaEnCurso || biombo.isEmpty()) {
            return -1;
        }
        int bolita = biombo.remove(0);
        historialOrdenado.add(bolita);
        historialConjunto.add(bolita);
        return bolita;
    }

    /**
     * Registra un cartón vendido en el servidor para poder validarlo por su serial.
     *
     * @param carton cartón generado y asignado a un jugador.
     */
    public synchronized void registrarCarton(Carton carton) {
        if (carton != null && carton.getSerial() != null) {
            cartonesVendidos.put(carton.getSerial(), carton);
        }
    }

    /**
     * Busca un cartón vendido por su serial único.
     *
     * @param serial serial del cartón.
     * @return el {@link Carton} correspondiente, o null si no existe.
     */
    public synchronized Carton obtenerCartonPorSerial(String serial) {
        return cartonesVendidos.get(serial);
    }

    /**
     * Finaliza la partida actual.
     */
    public synchronized void finalizarPartida() {
        this.partidaEnCurso = false;
    }

    /**
     * Limpia los cartones vendidos (útil al iniciar una nueva ronda de ventas).
     */
    public synchronized void limpiarCartones() {
        cartonesVendidos.clear();
    }

    public synchronized Set<Integer> getHistorialBolitas() {
        return Collections.unmodifiableSet(new HashSet<>(historialConjunto));
    }

    public synchronized List<Integer> getHistorialOrdenado() {
        return Collections.unmodifiableList(new ArrayList<>(historialOrdenado));
    }

    public synchronized TipoJuego getModalidadActiva() {
        return modalidadActiva;
    }

    public synchronized boolean isPartidaEnCurso() {
        return partidaEnCurso;
    }

    public synchronized int getBolitasRestantes() {
        return biombo.size();
    }
}
