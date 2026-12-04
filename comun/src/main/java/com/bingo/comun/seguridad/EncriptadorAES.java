package com.bingo.comun.seguridad;

import javax.crypto.Cipher;
import javax.crypto.spec.IvParameterSpec;
import javax.crypto.spec.SecretKeySpec;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.util.Arrays;
import java.util.Base64;

public class EncriptadorAES {
    // Clave fija de 16 bytes (128 bits) compartida entre cliente y servidor
    private static final byte[] CLAVE_SECRETA = "BingoRedesUCAB26".getBytes(StandardCharsets.UTF_8);
    private static final String ALGORITMO = "AES/CBC/PKCS5Padding";

    public static String encriptar(String textoPlano) throws Exception {
        byte[] iv = new byte[16];
        new SecureRandom().nextBytes(iv);

        Cipher cipher = Cipher.getInstance(ALGORITMO);
        cipher.init(Cipher.ENCRYPT_MODE, new SecretKeySpec(CLAVE_SECRETA, "AES"), new IvParameterSpec(iv));
        byte[] cifrado = cipher.doFinal(textoPlano.getBytes(StandardCharsets.UTF_8));

        // Guardamos el IV delante del texto cifrado para poder descifrarlo en el servidor
        byte[] combinado = new byte[iv.length + cifrado.length];
        System.arraycopy(iv, 0, combinado, 0, iv.length);
        System.arraycopy(cifrado, 0, combinado, iv.length, cifrado.length);

        return Base64.getEncoder().encodeToString(combinado);
    }

    public static String desencriptar(String textoCifradoBase64) throws Exception {
        byte[] combinado = Base64.getDecoder().decode(textoCifradoBase64);
        byte[] iv = Arrays.copyOfRange(combinado, 0, 16);
        byte[] cifrado = Arrays.copyOfRange(combinado, 16, combinado.length);

        Cipher cipher = Cipher.getInstance(ALGORITMO);
        cipher.init(Cipher.DECRYPT_MODE, new SecretKeySpec(CLAVE_SECRETA, "AES"), new IvParameterSpec(iv));
        byte[] original = cipher.doFinal(cifrado);

        return new String(original, StandardCharsets.UTF_8);
    }
}
