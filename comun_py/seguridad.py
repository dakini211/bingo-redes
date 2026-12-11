"""Encriptación AES-128 CBC compartida entre cliente y servidor."""

import base64
import os

from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


class EncriptadorAES:
    """Provee cifrado y descifrado AES/CBC/PKCS7 con IV aleatorio de 16 bytes."""

    CLAVE_SECRETA: bytes = b"BingoRedesUCAB26"

    @classmethod
    def encriptar(cls, texto_plano: str) -> str:
        iv = os.urandom(16)
        padder = padding.PKCS7(128).padder()
        datos_padded = padder.update(texto_plano.encode("utf-8")) + padder.finalize()

        cipher = Cipher(algorithms.AES(cls.CLAVE_SECRETA), modes.CBC(iv))
        encryptor = cipher.encryptor()
        cifrado = encryptor.update(datos_padded) + encryptor.finalize()

        return base64.b64encode(iv + cifrado).decode("ascii")

    @classmethod
    def desencriptar(cls, texto_cifrado_base64: str) -> str:
        combinado = base64.b64decode(texto_cifrado_base64)
        iv = combinado[:16]
        cifrado = combinado[16:]

        cipher = Cipher(algorithms.AES(cls.CLAVE_SECRETA), modes.CBC(iv))
        decryptor = cipher.decryptor()
        datos_padded = decryptor.update(cifrado) + decryptor.finalize()

        unpadder = padding.PKCS7(128).unpadder()
        original = unpadder.update(datos_padded) + unpadder.finalize()
        return original.decode("utf-8")
