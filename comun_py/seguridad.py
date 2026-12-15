"""Encriptación compartida entre cliente y servidor (sin dependencias externas obligatorias)."""

import base64
import hashlib
import os

try:
    from cryptography.hazmat.primitives import padding
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

    _TIENE_CRYPTOGRAPHY = True
except ImportError:
    _TIENE_CRYPTOGRAPHY = False


class EncriptadorAES:
    """Provee cifrado y descifrado simétrico con IV aleatorio de 16 bytes.

    Usa AES-128 CBC si `cryptography` está instalado; en caso contrario usa
    cifrado de flujo SHA-256 en modo CTR en Python puro (ideal para PCs sin internet).
    """

    CLAVE_SECRETA: bytes = b"BingoRedesUCAB26"

    @classmethod
    def encriptar(cls, texto_plano: str) -> str:
        iv = os.urandom(16)
        datos = texto_plano.encode("utf-8")

        if _TIENE_CRYPTOGRAPHY:
            padder = padding.PKCS7(128).padder()
            datos_padded = padder.update(datos) + padder.finalize()
            cipher = Cipher(algorithms.AES(cls.CLAVE_SECRETA), modes.CBC(iv))
            encryptor = cipher.encryptor()
            cifrado = encryptor.update(datos_padded) + encryptor.finalize()
        else:
            cifrado = cls._xor_keystream(datos, iv)

        return base64.b64encode(iv + cifrado).decode("ascii")

    @classmethod
    def desencriptar(cls, texto_cifrado_base64: str) -> str:
        combinado = base64.b64decode(texto_cifrado_base64)
        iv = combinado[:16]
        cifrado = combinado[16:]

        if _TIENE_CRYPTOGRAPHY:
            cipher = Cipher(algorithms.AES(cls.CLAVE_SECRETA), modes.CBC(iv))
            decryptor = cipher.decryptor()
            datos_padded = decryptor.update(cifrado) + decryptor.finalize()
            unpadder = padding.PKCS7(128).unpadder()
            original = unpadder.update(datos_padded) + unpadder.finalize()
        else:
            original = cls._xor_keystream(cifrado, iv)

        return original.decode("utf-8")

    @classmethod
    def _xor_keystream(cls, datos: bytes, iv: bytes) -> bytes:
        resultado = bytearray(len(datos))
        contador = 0
        pos = 0
        while pos < len(datos):
            bloque = hashlib.sha256(cls.CLAVE_SECRETA + iv + contador.to_bytes(4, "big")).digest()
            for b in bloque:
                if pos >= len(datos):
                    break
                resultado[pos] = datos[pos] ^ b
                pos += 1
            contador += 1
        return bytes(resultado)
