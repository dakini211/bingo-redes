"""Cliente TCP para conectarse al servidor de Bingo en red LAN."""

import socket
import threading
from typing import Callable, Optional

from comun_py.protocolo import Mensaje, TipoMensaje
from comun_py.seguridad import EncriptadorAES


class ClienteTCP:
    """Gestiona la conexión TCP del jugador y la escucha en segundo plano."""

    def __init__(
        self,
        on_mensaje: Optional[Callable[[Mensaje], None]] = None,
        on_desconexion: Optional[Callable[[str], None]] = None,
    ) -> None:
        self._socket: Optional[socket.socket] = None
        self._conectado = False
        self._send_lock = threading.Lock()
        self._on_mensaje = on_mensaje or (lambda m: None)
        self._on_desconexion = on_desconexion or (lambda motivo: None)

    def conectar(self, host: str, puerto: int = 5000, timeout: float = 5.0) -> None:
        """Establece conexión TCP con el servidor LAN e inicia el hilo receptor."""
        if self._conectado:
            return
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        sock.connect((host, puerto))
        sock.settimeout(None)
        self._socket = sock
        self._conectado = True

        hilo = threading.Thread(target=self._bucle_escucha, daemon=True)
        hilo.start()

    def desconectar(self) -> None:
        """Cierra la conexión TCP de forma segura ante llamadas concurrentes."""
        self._conectado = False
        sock = self._socket
        self._socket = None
        if sock is not None:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                sock.close()
            except OSError:
                pass

    def enviar_login(self, id_usuario: str, password: str) -> bool:
        """Envía credenciales encriptadas al servidor."""
        payload = {
            "id": EncriptadorAES.encriptar(id_usuario),
            "password": EncriptadorAES.encriptar(password),
        }
        return self.enviar(Mensaje.crear(TipoMensaje.LOGIN, payload))

    def comprar_cartones(self, cantidad: int) -> bool:
        """Solicita la compra de 1 a 4 cartones."""
        return self.enviar(Mensaje.crear(TipoMensaje.COMPRAR_CARTONES, {"cantidad": cantidad}))

    def cantar_bingo(self, serial: str) -> bool:
        """Envía el serial del cartón ganador para validación en el servidor."""
        return self.enviar(Mensaje.crear(TipoMensaje.CANTAR_BINGO, {"serial": serial}))

    def enviar(self, mensaje: Mensaje) -> bool:
        """Envía un mensaje JSON delimitado por salto de línea."""
        if not self._conectado or not self._socket:
            return False
        trama = (mensaje.a_json() + "\n").encode("utf-8")
        with self._send_lock:
            try:
                self._socket.sendall(trama)
                return True
            except OSError:
                self.desconectar()
                return False

    def is_conectado(self) -> bool:
        return self._conectado

    def _bucle_escucha(self) -> None:
        motivo = "Conexión cerrada por el servidor"
        try:
            assert self._socket is not None
            with self._socket.makefile("r", encoding="utf-8") as lector:
                for linea in lector:
                    linea = linea.strip()
                    if not linea:
                        continue
                    try:
                        mensaje = Mensaje.desde_json(linea)
                        self._on_mensaje(mensaje)
                    except Exception:
                        pass
        except OSError as exc:
            motivo = str(exc)
        finally:
            estaba_conectado = self._conectado
            self.desconectar()
            if estaba_conectado:
                self._on_desconexion(motivo)
