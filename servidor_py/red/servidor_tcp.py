"""Servidor TCP multi-hilo para el juego de Bingo en red LAN."""

import socket
import sqlite3
import threading
from typing import Callable, Dict, Optional

from comun_py.modelo import TipoJuego, Usuario
from comun_py.protocolo import Mensaje, TipoMensaje
from comun_py.seguridad import EncriptadorAES
from servidor_py.bd.conexion_sqlite import ConexionSQLite
from servidor_py.bd.round_store import RoundSettings, RoundStore
from servidor_py.bd.usuario_dao import UsuarioDAO
from servidor_py.logica.generador_cartones import GeneradorCartones
from servidor_py.logica.gestor_partida import GestorPartida
from servidor_py.logica.validador_bingo import ValidadorBingo
from servidor_py.money import cents


class SesionCliente:
    """Representa una conexión TCP activa de un jugador."""

    def __init__(self, conn: socket.socket, addr: tuple) -> None:
        self.conn = conn
        self.addr = addr
        self.usuario: Optional[Usuario] = None
        self._send_lock = threading.Lock()

    def enviar(self, mensaje: Mensaje) -> bool:
        """Envía un mensaje JSON delimitado por salto de línea de forma segura entre hilos."""
        trama = (mensaje.a_json() + "\n").encode("utf-8")
        with self._send_lock:
            try:
                self.conn.sendall(trama)
                return True
            except OSError:
                return False

    def cerrar(self) -> None:
        try:
            self.conn.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self.conn.close()
        except OSError:
            pass


class ServidorTCP:
    """Administra conexiones TCP en LAN, autenticación, compra de cartones y flujo de partida."""

    def __init__(
        self,
        host: str = "0.0.0.0",
        puerto: int = 5000,
        precio_carton: float = 10.0,
        premio_partida: float = 100.0,
        on_log: Optional[Callable[[str], None]] = None,
        on_clientes_cambio: Optional[Callable[[], None]] = None,
        on_ganador: Optional[Callable[[dict], None]] = None,
    ) -> None:
        self.host = host
        self.puerto = puerto
        self.precio_carton = precio_carton
        self.premio_partida = premio_partida

        self.dao = UsuarioDAO()
        self.gestor = GestorPartida()

        self._on_log = on_log or (lambda msg: None)
        self._on_clientes_cambio = on_clientes_cambio or (lambda: None)
        self._on_ganador = on_ganador or (lambda info: None)

        self._server_socket: Optional[socket.socket] = None
        self._ejecutando = False
        self._sesiones_lock = threading.Lock()
        # A purchase, a draw and a claim cannot change the same round at once.
        self._round_lock = threading.Lock()
        self._sesiones: Dict[str, SesionCliente] = {}  # id_usuario -> SesionCliente
        self._duenos_carton: Dict[str, str] = {}       # serial -> id_usuario

    def inicializar_admin_por_defecto(self) -> None:
        """Crea el superusuario admin/admin123 y 3 jugadores de prueba si no existen en BD."""
        usuarios = self.dao.listar_usuarios()
        if not any(u.es_admin for u in usuarios):
            admin = Usuario(
                id="admin",
                nombre="Administrador",
                telefono="",
                saldo=0.0,
                es_admin=True,
            )
            self.dao.registrar_usuario(admin, "admin123")

        jugadores_defecto = [
            Usuario(id="jugador1", nombre="Jugador 1", telefono="04140000001", saldo=100.0, es_admin=False),
            Usuario(id="jugador2", nombre="Jugador 2", telefono="04140000002", saldo=100.0, es_admin=False),
            Usuario(id="jugador3", nombre="Jugador 3", telefono="04140000003", saldo=100.0, es_admin=False),
        ]
        for jugador in jugadores_defecto:
            if self.dao.obtener_por_id(jugador.id) is None:
                self.dao.registrar_usuario(jugador, "1234")

    def contar_cartones_usuario(self, id_usuario: str) -> int:
        """Devuelve la cantidad de cartones asignados al usuario en la ronda actual."""
        with self._sesiones_lock:
            return sum(1 for dueno in self._duenos_carton.values() if dueno == id_usuario)

    def total_cartones_vendidos(self) -> int:
        """Devuelve el total de cartones vendidos en la ronda actual."""
        with self._sesiones_lock:
            return len(self._duenos_carton)

    def obtener_cartones_usuario(self, id_usuario: str) -> list:
        """Devuelve los objetos Carton asignados al usuario en la ronda actual."""
        with self._sesiones_lock:
            seriales = [s for s, dueno in self._duenos_carton.items() if dueno == id_usuario]
        cartones = []
        for serial in seriales:
            c = self.gestor.obtener_carton_por_serial(serial)
            if c is not None:
                cartones.append(c)
        return cartones

    def notificar_config_partida(self) -> None:
        """Difunde precio por cartón, premio actual y modalidad a todos los clientes conectados."""
        modalidad = self.gestor.get_modalidad_activa()
        self.broadcast(
            Mensaje.crear(
                TipoMensaje.CONFIG_PARTIDA,
                {
                    "precio_carton": float(self.precio_carton),
                    "premio_partida": float(self.premio_partida),
                    "modalidad": modalidad.name,
                    "descripcion": modalidad.value,
                    "partida_en_curso": self.gestor.is_partida_en_curso(),
                },
            )
        )

    def _guardar_configuracion_venta(self, settings: RoundSettings) -> None:
        # Ya hay cartones cobrados. Recuperar también las condiciones de la venta.
        if self.total_cartones_vendidos():
            with ConexionSQLite.transaction() as conn:
                RoundStore.save_settings(conn, settings, started=False)

    def configurar_montos(self, precio: float, premio: float) -> None:
        with self._round_lock:
            if self.gestor.is_partida_en_curso():
                return
            if cents(precio) <= 0 or cents(premio) <= 0:
                raise ValueError("Los montos deben ser positivos.")
            if (precio, premio) != (self.precio_carton, self.premio_partida):
                self._guardar_configuracion_venta(
                    RoundSettings(self.gestor.get_modalidad_activa(), precio, premio)
                )
                self.precio_carton, self.premio_partida = precio, premio

    def cambiar_modalidad(self, modalidad: TipoJuego) -> None:
        with self._round_lock:
            if modalidad is None or self.gestor.is_partida_en_curso():
                return
            self._guardar_configuracion_venta(RoundSettings(modalidad, self.precio_carton, self.premio_partida))
            self.gestor.set_modalidad_activa(modalidad)
            self._on_log(f"Modalidad cambiada a: {modalidad.value} (cartones conservados)")
            self.notificar_config_partida()

    def delete_player(self, player_id: str) -> bool:
        with self._round_lock:
            if not self.dao.eliminar_usuario(player_id):
                return False
            self.desconectar_usuario(player_id, "Tu cuenta fue eliminada por el administrador.")
            return True

    def desconectar_usuario(self, id_usuario: str, motivo: str = "Sesión cerrada por el administrador") -> bool:
        """Desconecta activamente la sesión TCP de un usuario si está conectado."""
        with self._sesiones_lock:
            sesion = self._sesiones.pop(id_usuario, None)
        if sesion is None:
            return False
        sesion.enviar(Mensaje.crear(TipoMensaje.ERROR, {"mensaje": motivo}))
        sesion.cerrar()
        self._on_clientes_cambio()
        return True

    def notificar_saldo_usuario(self, id_usuario: str, nuevo_saldo: float) -> bool:
        """Actualiza el saldo en caché y envía ACTUALIZAR_SALDO si el jugador está conectado."""
        with self._sesiones_lock:
            sesion = self._sesiones.get(id_usuario)
            if sesion is None or sesion.usuario is None:
                return False
            sesion.usuario.saldo = float(nuevo_saldo)
        enviado = sesion.enviar(
            Mensaje.crear(TipoMensaje.ACTUALIZAR_SALDO, {"saldo": float(nuevo_saldo)})
        )
        self._on_clientes_cambio()
        return enviado

    def reiniciar_ronda(self, conservar_cartones: bool = False) -> None:
        with self._round_lock:
            with ConexionSQLite.transaction() as conn:
                RoundStore.clear(conn, keep_cards=conservar_cartones)
            self.gestor.reset_round()
            if not conservar_cartones:
                self.gestor.limpiar_cartones()
                with self._sesiones_lock:
                    self._duenos_carton.clear()
                self._on_log("Nueva ronda preparada. Cartones reiniciados.")
            else:
                self._on_log("Tablero reiniciado. Cartones de los jugadores conservados.")
            self._on_clientes_cambio()
            modalidad = self.gestor.get_modalidad_activa()
            self.broadcast(
                Mensaje.crear(
                    TipoMensaje.NUEVA_RONDA,
                    {
                        "precio_carton": float(self.precio_carton),
                        "premio_partida": float(self.premio_partida),
                        "limpiar_cartones": not conservar_cartones,
                        "modalidad": modalidad.name,
                        "descripcion": modalidad.value,
                    },
                )
            )

    def _restore_round(self) -> None:
        for player_id, card in RoundStore.load_cards():
            self.gestor.registrar_carton(card)
            self._duenos_carton[card.serial] = player_id

        game = RoundStore.load_game()
        if game:
            settings, started, history = game
            self.precio_carton, self.premio_partida = settings.price, settings.prize
            if started:
                self.gestor.iniciar_partida(settings.mode, history=history)
                self._on_log(f"Partida recuperada con {len(history)} bolitas cantadas.")
            else:
                self.gestor.set_modalidad_activa(settings.mode)
                self._on_log("Venta recuperada. La partida aún no ha comenzado.")

    def iniciar(self) -> None:
        """Abre el socket TCP en 0.0.0.0 y comienza a aceptar clientes en un hilo daemon."""
        if self._ejecutando:
            return

        self._server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            self._server_socket.bind((self.host, self.puerto))
            self._restore_round()
            self._server_socket.listen(16)
        except Exception:
            self._server_socket.close()
            self._server_socket = None
            raise
        self._ejecutando = True

        hilo = threading.Thread(target=self._bucle_aceptar, daemon=True)
        hilo.start()
        self._on_log(f"Servidor TCP escuchando en {self.host}:{self.puerto}")

    def detener(self) -> None:
        """Detiene el servidor y cierra todas las sesiones activas."""
        self._ejecutando = False
        if self._server_socket:
            try:
                self._server_socket.close()
            except OSError:
                pass
            self._server_socket = None

        with self._round_lock, self._sesiones_lock:
            for sesion in list(self._sesiones.values()):
                sesion.cerrar()
            self._sesiones.clear()

    def iniciar_partida(self, modalidad: TipoJuego) -> None:
        with self._round_lock:
            if self.gestor.is_partida_en_curso():
                return
            settings = RoundSettings(modalidad, self.precio_carton, self.premio_partida)
            with ConexionSQLite.transaction() as conn:
                RoundStore.save_settings(conn, settings, started=True)
            self.gestor.iniciar_partida(modalidad)
            self._on_log(f"Partida iniciada - Modalidad: {modalidad.value}")
            self.broadcast(
                Mensaje.crear(
                    TipoMensaje.INICIO_JUEGO,
                    {"modalidad": modalidad.name, "descripcion": modalidad.value},
                )
            )

    def sacar_y_enviar_bolita(self) -> int:
        with self._round_lock:
            number = self.gestor.next_number()
            if number is None:
                # Players may still be waiting for automatic marking or bingo.
                return -1
            RoundStore.record_draw(number)
            self.gestor.sacar_siguiente_bolita()
            self._on_log(f"Bolita cantada: {number}")
            self.broadcast(
                Mensaje.crear(
                    TipoMensaje.BOLITA,
                    {"numero": number, "historial": self.gestor.get_historial_ordenado()},
                )
            )
            return number

    def broadcast(self, mensaje: Mensaje) -> None:
        """Envía un mensaje a todos los clientes autenticados."""
        with self._sesiones_lock:
            sesiones = list(self._sesiones.values())
        for sesion in sesiones:
            sesion.enviar(mensaje)

    def obtener_usuarios_conectados(self) -> list[Usuario]:
        with self._sesiones_lock:
            return [s.usuario for s in self._sesiones.values() if s.usuario is not None]

    def _bucle_aceptar(self) -> None:
        while self._ejecutando and self._server_socket:
            try:
                conn, addr = self._server_socket.accept()
                try:
                    conn.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
                except OSError:
                    pass
                sesion = SesionCliente(conn, addr)
                hilo = threading.Thread(target=self._atender_cliente, args=(sesion,), daemon=True)
                hilo.start()
            except OSError:
                break

    def _atender_cliente(self, sesion: SesionCliente) -> None:
        self._on_log(f"Conexión entrante desde {sesion.addr[0]}:{sesion.addr[1]}")
        try:
            with sesion.conn.makefile("r", encoding="utf-8") as lector:
                for linea in lector:
                    linea = linea.strip()
                    if not linea:
                        continue
                    try:
                        mensaje = Mensaje.desde_json(linea)
                        with self._round_lock:
                            if not self._ejecutando:
                                break
                            self._procesar_mensaje(sesion, mensaje)
                    except sqlite3.Error:
                        self._on_log("No se pudo completar la operación en la base de datos.")
                        sesion.enviar(Mensaje.crear(TipoMensaje.ERROR, {
                            "mensaje": "Error de base de datos. Intenta de nuevo.",
                        }))
                    except (ValueError, KeyError, TypeError, AttributeError):
                        sesion.enviar(Mensaje.crear(TipoMensaje.ERROR, {"mensaje": "Solicitud inválida."}))
        except OSError:
            pass
        finally:
            self._desconectar_sesion(sesion)

    def _procesar_mensaje(self, sesion: SesionCliente, mensaje: Mensaje) -> None:
        tipo = mensaje.tipo
        datos = mensaje.obtener_datos() or {}

        if tipo == TipoMensaje.LOGIN:
            if sesion.usuario is not None:
                sesion.enviar(Mensaje.crear(TipoMensaje.ERROR, {"mensaje": "Ya tienes una sesión activa."}))
                return
            self._manejar_login(sesion, datos)
            return

        if sesion.usuario is None:
            sesion.enviar(Mensaje.crear(TipoMensaje.ERROR, {"mensaje": "Debe iniciar sesión primero"}))
            return

        with self._sesiones_lock:
            if self._sesiones.get(sesion.usuario.id) is not sesion:
                return

        if tipo == TipoMensaje.COMPRAR_CARTONES:
            self._manejar_compra_cartones(sesion, datos)
        elif tipo == TipoMensaje.CANTAR_BINGO:
            self._manejar_cantar_bingo(sesion, datos)
        else:
            sesion.enviar(Mensaje.crear(TipoMensaje.ERROR, {"mensaje": f"Operación no soportada: {tipo.value}"}))

    def _manejar_login(self, sesion: SesionCliente, datos: dict) -> None:
        try:
            id_usuario = EncriptadorAES.desencriptar(datos["id"])
            password = EncriptadorAES.desencriptar(datos["password"])
        except Exception:
            sesion.enviar(Mensaje.crear(TipoMensaje.LOGIN_ERROR, {"mensaje": "Error al descifrar credenciales"}))
            return

        usuario = self.dao.validar_login(id_usuario, password)
        if usuario is None:
            sesion.enviar(Mensaje.crear(TipoMensaje.LOGIN_ERROR, {"mensaje": "ID o contraseña incorrectos"}))
            return
        if usuario.es_admin:
            sesion.enviar(
                Mensaje.crear(
                    TipoMensaje.LOGIN_ERROR,
                    {"mensaje": "Las cuentas de administrador solo operan en la consola del servidor."},
                )
            )
            return

        sesion_anterior: Optional[SesionCliente] = None
        with self._sesiones_lock:
            sesion_anterior = self._sesiones.get(usuario.id)
            sesion.usuario = usuario
            self._sesiones[usuario.id] = sesion

        if sesion_anterior is not None and sesion_anterior is not sesion:
            self._on_log(f"Reconexión detectada para {usuario.id}: cerrando sesión anterior.")
            sesion_anterior.enviar(
                Mensaje.crear(
                    TipoMensaje.ERROR,
                    {"mensaje": "Se inició sesión con tu cuenta desde otra conexión."},
                )
            )
            sesion_anterior.cerrar()

        self._on_log(f"Usuario conectado: {usuario.id} ({usuario.nombre})")
        self._on_clientes_cambio()
        sesion.enviar(Mensaje.crear(TipoMensaje.LOGIN_OK, usuario))
        modalidad_actual = self.gestor.get_modalidad_activa()
        sesion.enviar(
            Mensaje.crear(
                TipoMensaje.CONFIG_PARTIDA,
                {
                    "precio_carton": float(self.precio_carton),
                    "premio_partida": float(self.premio_partida),
                    "modalidad": modalidad_actual.name,
                    "descripcion": modalidad_actual.value,
                    "partida_en_curso": self.gestor.is_partida_en_curso(),
                },
            )
        )

        # Re-sincronizar cartones o partida en curso al reconectar o entrar tarde
        cartones_previos = self.obtener_cartones_usuario(usuario.id)
        if cartones_previos:
            sesion.enviar(Mensaje.crear(TipoMensaje.CARTONES_ASIGNADOS, cartones_previos))

        if self.gestor.is_partida_en_curso():
            modalidad = self.gestor.get_modalidad_activa()
            sesion.enviar(
                Mensaje.crear(
                    TipoMensaje.INICIO_JUEGO,
                    {"modalidad": modalidad.name, "descripcion": modalidad.value},
                )
            )
            historial = self.gestor.get_historial_ordenado()
            if historial:
                sesion.enviar(
                    Mensaje.crear(
                        TipoMensaje.BOLITA,
                        {"numero": historial[-1], "historial": historial},
                    )
                )

    def _manejar_compra_cartones(self, sesion: SesionCliente, datos: dict) -> None:
        if self.gestor.is_partida_en_curso():
            sesion.enviar(Mensaje.crear(TipoMensaje.ERROR, {"mensaje": "No se pueden comprar cartones con partida en curso"}))
            return

        cantidad = datos.get("cantidad")
        if type(cantidad) is not int or not 1 <= cantidad <= 4:
            sesion.enviar(Mensaje.crear(TipoMensaje.ERROR, {"mensaje": "Solo puede comprar entre 1 y 4 cartones"}))
            return

        assert sesion.usuario is not None
        actuales = self.contar_cartones_usuario(sesion.usuario.id)
        if actuales + cantidad > 4:
            sesion.enviar(
                Mensaje.crear(
                    TipoMensaje.ERROR,
                    {"mensaje": f"Límite máximo de 4 cartones por ronda (ya posee {actuales})."},
                )
            )
            return

        cost = cantidad * cents(self.precio_carton)
        cartones = [GeneradorCartones.generar_carton() for _ in range(cantidad)]
        settings = RoundSettings(self.gestor.get_modalidad_activa(), self.precio_carton, self.premio_partida)
        if not self.dao.cobrar_cartones(sesion.usuario.id, cost / 100, cards=cartones, settings=settings):
            sesion.enviar(Mensaje.crear(TipoMensaje.ERROR, {"mensaje": "Saldo insuficiente para comprar cartones"}))
            return

        for carton in cartones:
            self.gestor.registrar_carton(carton)
            with self._sesiones_lock:
                self._duenos_carton[carton.serial] = sesion.usuario.id
        sesion.usuario = self.dao.obtener_por_id(sesion.usuario.id)

        self._on_log(f"{sesion.usuario.id} compró {cantidad} cartón(es)")
        self._on_clientes_cambio()
        sesion.enviar(Mensaje.crear(TipoMensaje.CARTONES_ASIGNADOS, cartones))
        sesion.enviar(Mensaje.crear(TipoMensaje.ACTUALIZAR_SALDO, {"saldo": sesion.usuario.saldo}))

    def _manejar_cantar_bingo(self, sesion: SesionCliente, datos: dict) -> None:
        serial = datos.get("serial", "")
        assert sesion.usuario is not None

        if not self.gestor.is_partida_en_curso():
            sesion.enviar(Mensaje.crear(TipoMensaje.BINGO_INVALIDO, {"mensaje": "No hay partida en curso"}))
            return

        with self._sesiones_lock:
            dueno = self._duenos_carton.get(serial)

        if dueno != sesion.usuario.id:
            sesion.enviar(Mensaje.crear(TipoMensaje.BINGO_INVALIDO, {"mensaje": "El cartón no pertenece al usuario"}))
            return

        carton = self.gestor.obtener_carton_por_serial(serial)
        if carton is None:
            sesion.enviar(Mensaje.crear(TipoMensaje.BINGO_INVALIDO, {"mensaje": "Serial de cartón no encontrado"}))
            return

        es_valido = ValidadorBingo.es_ganador(
            carton,
            self.gestor.get_historial_bolitas(),
            self.gestor.get_modalidad_activa(),
        )

        if not es_valido:
            self._on_log(f"Bingo inválido cantado por {sesion.usuario.id} (serial {serial})")
            sesion.enviar(Mensaje.crear(TipoMensaje.BINGO_INVALIDO, {"mensaje": "El cartón aún no cumple la modalidad"}))
            return

        try:
            paid = self.dao.acreditar_premio(
                sesion.usuario.id, self.premio_partida, winning_serial=serial
            )
        except sqlite3.Error:
            paid = False

        if not paid:
            self._on_log("No se pudo acreditar el premio. La partida sigue activa.")
            sesion.enviar(Mensaje.crear(TipoMensaje.ERROR, {
                "codigo": "PAYOUT_FAILED",
                "mensaje": "No se pudo pagar el premio. Vuelve a cantar bingo.",
            }))
            return

        self.gestor.finalizar_partida()
        self.gestor.limpiar_cartones()
        with self._sesiones_lock:
            self._duenos_carton.clear()

        actualizado = self.dao.obtener_por_id(sesion.usuario.id)
        if actualizado:
            sesion.usuario = actualizado

        info_ganador = {
            "id": sesion.usuario.id,
            "nombre": sesion.usuario.nombre,
            "serial": serial,
            "premio": self.premio_partida,
        }

        self._on_log(f"¡GANADOR! {sesion.usuario.nombre} ({serial}) +${self.premio_partida}")
        self._on_clientes_cambio()
        sesion.enviar(Mensaje.crear(TipoMensaje.ACTUALIZAR_SALDO, {"saldo": sesion.usuario.saldo}))
        self.broadcast(Mensaje.crear(TipoMensaje.GANADOR, info_ganador))
        self._on_ganador(info_ganador)

    def _desconectar_sesion(self, sesion: SesionCliente) -> None:
        if sesion.usuario is not None:
            removida = False
            with self._sesiones_lock:
                if self._sesiones.get(sesion.usuario.id) is sesion:
                    self._sesiones.pop(sesion.usuario.id, None)
                    removida = True
            if removida:
                self._on_log(f"Usuario desconectado: {sesion.usuario.id}")
                self._on_clientes_cambio()
        sesion.cerrar()
