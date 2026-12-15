# Bingo en Red

Aplicación cliente-servidor de Bingo en red local desarrollada en **Java 21** y **JavaFX 21** con arquitectura Maven multimódulo, comunicación por sockets TCP, cifrado **AES-128** para credenciales y persistencia en **SQLite**.

## Estructura del proyecto

- `comun`: modelos (`Usuario`, `Carton`, `TipoJuego`), protocolo de mensajes JSON (`Mensaje`, `TipoMensaje`), cifrado (`EncriptadorAES`) y validación compartida de cartones (`ValidadorCarton`).
- `servidor`: servidor TCP multihilo (`ServidorTCP`, `ManejadorCliente`), lógica de partida y biombo 1-75 (`GestorPartida`, `GeneradorCartones`, `ValidadorBingo`), acceso a datos SQLite (`ConexionSQLite`, `UsuarioDAO`) e interfaz de administración (`ServidorApp`).
- `cliente`: cliente TCP (`ClienteTCP`) e interfaz de jugador (`ClienteApp`, `ArenaJugadorView`, `CartonView`, `TableroJugadorView`).

## Características principales

- **Red TCP y protocolo JSON:** el servidor escucha en el puerto `5000` (configurable en el inicio) y se comunica con múltiples clientes mediante objetos JSON por línea (`tipo` y `payload`).
- **Seguridad en login:** el ID de usuario y la contraseña se cifran con AES-128 (`AES/CBC/PKCS5Padding` con IV aleatorio en Base64) antes de transmitirse por red.
- **Persistencia en SQLite:** gestión CRUD de usuarios, roles (administrador / jugador) y saldos almacenados en `bingo.db`. Al iniciar por primera vez se crea el administrador por defecto (`admin` / `admin123`).
- **Reglas de juego:**
  - Cada jugador puede comprar entre 1 y 4 cartones 5x5 (casilla central libre) antes de iniciar la partida.
  - 5 modalidades de victoria: Línea Horizontal, Línea Vertical, Diagonal, Cuatro Esquinas y Cartón Lleno.
  - Biombo de 75 bolitas (B: 1-15, I: 16-30, N: 31-45, G: 46-60, O: 61-75) sincronizado en tiempo real con todos los clientes.
  - Marcado manual o automático a los 10 segundos de salir la bolita, y canto de Bingo manual o automático a los 10 segundos de completar el patrón.
  - Validación del cartón ganador en el servidor y acreditación automática del pozo acumulado al saldo del ganador.

## Requisitos

- JDK 21 (Eclipse Temurin / Adoptium u otro OpenJDK 21)
- Apache Maven 3.9+

## Compilación y pruebas

Desde la carpeta raíz `bingo-redes`:

```bash
mvn clean test package
```

Esto ejecuta las pruebas unitarias y de integración (`LogicaYBaseDatosTest`, `IntegracionRedBdTest`) y genera los ejecutables:

- `servidor/target/bingo-servidor.jar`
- `cliente/target/bingo-cliente.jar`

## Ejecución

En Windows se pueden usar los scripts incluidos:

```bat
ejecutar-servidor.bat
ejecutar-cliente.bat
```

O ejecutarlos directamente desde consola:

```bash
java -jar servidor/target/bingo-servidor.jar
java -jar cliente/target/bingo-cliente.jar
```
