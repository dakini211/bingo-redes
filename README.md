# Bingo en red local

## 1. Preparar las PC con Windows

1. Conecta **tres PC al mismo switch** por Ethernet.
2. Copia `BingoServidor.exe` a una carpeta con permiso de escritura en la PC del administrador y `BingoCliente.exe` a las otras dos.
3. Ejecuta `ipconfig` en el servidor. Anota la **IPv4 de Ethernet**.

**Si solo tienes el código**, ejecuta `generar-exes.bat` una vez con Python e Internet. Los ejecutables quedan en `dist`.

**Si la red no asigna IP**, abre `ncpa.cpl` → **Ethernet → Propiedades → IPv4 → Propiedades** en cada PC. En un switch aislado puedes usar estos valores.

| Servidor | Jugador 1 | Jugador 2 | Máscara común |
|---|---|---|---|
| `192.168.1.10` | `192.168.1.11` | `192.168.1.12` | `255.255.255.0` |

## 2. Configurar el servidor

1. Abre `BingoServidor.exe`. Usa las credenciales iniciales que muestra la ventana, deja el puerto TCP `5000` y pulsa **Iniciar Servidor**.
2. En **Usuarios y Saldos**, registra dos jugadores con ID distintos, nombre, contraseña y saldo de `50`. Deja **Es Administrador** desmarcado y pulsa **Registrar** para cada uno.
3. En **Control de Partida**, elige **Cuatro Esquinas**, precio `10` y premio `50`. Pulsa **Aplicar Precio / Premio**.

## 3. Conectar a cada jugador

1. Abre `BingoCliente.exe`. Reemplaza `127.0.0.1` por la IPv4 del servidor. Usa el puerto `5000` y una cuenta distinta en cada PC. Pulsa **Conectar y Entrar**.
2. Selecciona un cartón y pulsa **Comprar Cartones**. Cada jugador debe quedar con saldo de `40`.

## 4. Jugar y verificar

1. El **administrador** pulsa **Iniciar Partida** y luego **Sacar Bolita del Biombo** en cada turno. Las tres pantallas deben mostrar el mismo número.
2. Cada **jugador** marca las coincidencias y, al completar las cuatro esquinas, pulsa **¡CANTAR BINGO!** Cada acción tiene su propio plazo de 10 segundos antes de ejecutarse automáticamente.
3. Comprueba que las tres PC muestren el mismo ganador y serial. En **Usuarios y Saldos** deben figurar `90` para el ganador y `40` para el otro jugador. Pulsa **Nueva Ronda** para repetir.

Si falla la conexión, revisa la IP, el puerto y que el firewall del servidor permita la entrada TCP al puerto elegido desde la red del laboratorio.
