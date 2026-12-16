# Cómo probar el bingo en Windows

Usa una carpeta con permiso de escritura y Python 3 con Tkinter. En las pruebas
locales usamos Python 3.13. La primera instalación de dependencias requiere internet.

## Pruebas automáticas

Abre `test-windows.bat`. El archivo crea el entorno `.venv` si hace falta,
instala las dependencias y ejecuta las pruebas en bases de datos temporales.
Si aparece un error, la ventana queda abierta para leerlo.

## Partida de prueba

1. Abre `ejecutar-servidor-py.bat` e ingresa como administrador.
2. Crea dos jugadores de prueba. Anota la IP y el puerto que muestra el servidor.
3. Abre `ejecutar-cliente-py.bat` en cada equipo y usa un jugador distinto.
   En una sola PC puedes abrir dos clientes y usar `127.0.0.1`. Entre equipos
   de la misma red, usa la IP del servidor. El puerto inicial es `5000`.
4. Asigna un saldo de `0.30` a un jugador y un precio de `0.10` por cartón.
   Compra tres cartones. El saldo debe quedar en cero.
5. Elige la modalidad e inicia la partida. Comprueba que los dos clientes
   reciban los mismos números y que el selector de modalidad quede bloqueado.
6. Cierra el servidor con la ronda activa y vuelve a abrirlo desde la misma
   carpeta. Inicia sesión de nuevo en cada cliente. Deben aparecer los mismos
   cartones, el historial y el saldo, sin otro cobro.
7. Prueba el marcado manual. Deja pasar diez segundos sin marcar una casilla
   válida para comprobar el marcado automático. Cuando se complete el patrón,
   puedes cantar bingo o esperar otros diez segundos.
8. Verifica que ambos jugadores vean al mismo ganador y que solo él reciba
   el premio. Al preparar una nueva ronda, el tablero debe quedar vacío.

El servidor guarda `bingo.db` en la carpeta desde la que se ejecuta. Usa
un solo servidor por base de datos. Si cambias de carpeta o pasas de los
archivos de Python a los ejecutables, comprueba qué base de datos estás usando.

## Ejecutables

Abre `generar-exes.bat`. Primero ejecuta las pruebas. Si todo sale bien,
genera `dist\BingoServidor.exe` y `dist\BingoCliente.exe`. Cierra las
aplicaciones anteriores y repite la partida con los ejecutables en la red del
laboratorio.
