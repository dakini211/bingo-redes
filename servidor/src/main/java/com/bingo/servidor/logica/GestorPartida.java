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
    private final Map<String, String> duenoPorSerial = new HashMap<>();
    private final Map<String, List<Carton>> cartonesPorUsuario = new HashMap<>();

    private TipoJuego modalidadActiva = TipoJuego.CARTON_LLENO;
    private boolean partidaEnCurso = false;
    private double precioCarton = 10.0;
    private double pozoAcumulado = 0.0;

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
            pozoAcumulado += precioCarton;
        }
    }

    /**
     * Registra un cartón vendido asociándolo a su comprador.
     *
     * @param idUsuario identificador del jugador propietario.
     * @param carton    cartón generado y asignado al jugador.
     */
    public synchronized void registrarCarton(String idUsuario, Carton carton) {
        if (carton != null && carton.getSerial() != null && idUsuario != null) {
            registrarCarton(carton);
            duenoPorSerial.put(carton.getSerial(), idUsuario);
            cartonesPorUsuario.computeIfAbsent(idUsuario, k -> new ArrayList<>()).add(carton);
        }
    }

    public synchronized String obtenerDuenoCarton(String serial) {
        return duenoPorSerial.get(serial);
    }

    public synchronized List<Carton> obtenerCartonesUsuario(String idUsuario) {
        List<Carton> lista = cartonesPorUsuario.get(idUsuario);
        return lista == null ? Collections.emptyList() : Collections.unmodifiableList(new ArrayList<>(lista));
    }

    public synchronized int contarCartonesUsuario(String idUsuario) {
        List<Carton> lista = cartonesPorUsuario.get(idUsuario);
        return lista == null ? 0 : lista.size();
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
     * Limpia los cartones vendidos y reinicia el pozo (útil al iniciar una nueva ronda de ventas).
     */
    public synchronized void limpiarCartones() {
        cartonesVendidos.clear();
        duenoPorSerial.clear();
        cartonesPorUsuario.clear();
        pozoAcumulado = 0.0;
    }

    public synchronized double getPrecioCarton() {
        return precioCarton;
    }

    public synchronized void setPrecioCarton(double precioCarton) {
        if (precioCarton > 0) {
            this.precioCarton = precioCarton;
        }
    }

    public synchronized double getPozoAcumulado() {
        return pozoAcumulado;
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
