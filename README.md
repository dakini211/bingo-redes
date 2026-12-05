# Bingo en red · Contrato de comunicación propuesto (v1)

```mermaid
flowchart TD
    A["1. Conectar por IP y puerto, verificar TLS y saludar"] --> B["2. Identificarse"]
    B --> C["3. Pedir acceso al lobby"]
    C -->|Admitido| D["4. Comprar cartones"]
    D --> H["8. Recibir saldo privado"]
    D --> E["5. Recibir inicio"]
    E --> F["6. Recibir bolas"]
    F --> G["7. Cantar bingo"]
    G -->|Inválido| F
    G -->|Válido| H
    H -->|Premio| I["9. Recibir fin de partida"]
    F -->|Cancelación o sin bolas| I
    I --> J["10. Salir o reconectar"]
    J -->|Reconexión| A
```

Hay **10 procesos de red**. El flujo principal se lee desde la conexión hasta el cierre. Un corte puede llevar al paso 10 desde cualquier punto.

**Qué existe en Java.** El módulo `comun` define la envoltura JSON y 12 tipos de mensaje. Para completar el contrato se proponen cinco tipos adicionales: `SALUDO`, `SALUDO_OK`, `ENTRAR_LOBBY`, `LOBBY_OK` y `FIN_PARTIDA`. Estos cinco todavía deben incorporarse a `TipoMensaje` al implementar el protocolo. Las fichas siguientes definen el intercambio previsto.

## Reglas comunes

- **Dirección.** Ambos equipos configuran el mismo puerto (propuesta: `5050`). La IP que se escribe en el cliente es la del equipo servidor en la LAN. No hace falta buscar jugadores por la red. El sistema operativo realiza el intercambio TCP y Java entrega cada conexión aceptada al servidor.
- **Seguridad.** Se propone TLS 1.2 o 1.3. Los clientes deben confiar en el certificado del laboratorio y verificar el nombre o la IP que figure en él antes de enviar `LOGIN`.
- **Formato.** Un objeto JSON en UTF-8 por línea, terminado en LF. Un receptor junta fragmentos hasta el LF y separa las líneas si llegan varias juntas. Límite propuesto: 65 536 bytes antes del LF. Una línea ilegible o demasiado larga cierra el socket. Cada socket envía líneas completas en orden.
- **Campos.** `tipo` es el nombre del mensaje. Si hay datos, `payload` es un **texto** que contiene otro JSON. En las fichas, las llaves muestran los campos de ese JSON interior. Los mensajes sin datos omiten `payload`.
- **Orden.** El cliente espera la respuesta de cada solicitud antes de enviar la siguiente. Los avisos del servidor pueden llegar mientras espera. Un mensaje fuera de fase recibe `ERROR {codigo, motivo}`. Las solicitudes de una partida distinta reciben `PARTIDA_INCORRECTA`. Si hay un `operacionId` válido en la solicitud rechazada, se devuelve en el error.
- **Esperas.** Propuesta inicial de 5 segundos para conectar, negociar TLS o esperar una respuesta. Si vence el plazo, el cliente cierra el socket y ofrece reconectar. Un lobby sin sorteos puede estar en silencio: la espera de una respuesta y la espera de una bola son distintas. Para detectar conexiones inactivas por un corte, ambos extremos habilitan TCP keepalive; el tiempo de detección depende del sistema operativo.

Ejemplo de una bola tal como viaja en la conexión:

```json
{"tipo":"BOLITA","payload":"{\"partidaId\":\"p1\",\"turno\":1,\"numero\":7}"}
```

## 1. Abrir la conexión y acordar la versión

El administrador indica la IP o el nombre del servidor y el puerto. El servidor escucha en la interfaz de la LAN. El cliente inicia la conexión. Al aceptarla, el servidor obtiene un socket exclusivo para ese cliente. La IP identifica un extremo de red; la identidad del jugador se comprueba en el paso 2.

```mermaid
sequenceDiagram
    participant C as Cliente
    participant S as Servidor
    C->>S: TCP SYN
    S-->>C: TCP SYN-ACK
    C->>S: TCP ACK
    C->>S: Iniciar TLS
    S-->>C: Certificado del servidor
    C->>C: Verificar confianza y nombre o IP
    C->>S: SALUDO con versión
    alt Versión 1
        S-->>C: SALUDO_OK con versión 1
    else Versión incompatible
        S-->>C: ERROR de versión y cierre
    end
```

| Mensaje de entrada o aviso | Respuesta o efecto |
| --- | --- |
| `SALUDO {version: 1}` | `SALUDO_OK {version: 1}`. Con otra versión, `ERROR` con código `VERSION` y cierre. Si falla TCP o TLS, el cliente indica el fallo y no envía credenciales. |

## 2. Identificar al jugador

Con el saludo aceptado, el servidor vincula el usuario al socket. Una sesión identificada todavía debe pedir acceso al lobby.

```mermaid
sequenceDiagram
    participant C as Cliente
    participant S as Servidor
    C->>S: LOGIN
    alt Credenciales válidas y cuenta disponible
        S-->>C: LOGIN_OK
    else Credenciales inválidas o sesión ya activa
        S-->>C: LOGIN_ERROR
    end
```

| Mensaje de entrada o aviso | Respuesta o efecto |
| --- | --- |
| `LOGIN {id, clave}`. Los dos textos viajan cifrados por TLS. La propuesta v1 envía ambos campos como texto dentro del canal TLS verificado. | `LOGIN_OK {id, nombre, saldo}` o `LOGIN_ERROR {codigo, motivo}`. `CREDENCIALES` permite reintentar. `SESION_ACTIVA` conserva la primera sesión. |

## 3. Pedir acceso al lobby

El lobby es la sala de espera de una partida. Para esta versión se propone una sola sala por servidor. El administrador abre la sala antes de aceptar jugadores.

```mermaid
sequenceDiagram
    participant C as Cliente
    participant S as Servidor
    C->>S: ENTRAR_LOBBY
    alt Sala abierta o jugador que vuelve a su partida
        S-->>C: LOBBY_OK con el estado actual
    else Sin partida o partida ya iniciada para un jugador nuevo
        S-->>C: ERROR
    end
```

| Mensaje de entrada o aviso | Respuesta o efecto |
| --- | --- |
| `ENTRAR_LOBBY` sin datos, después de `LOGIN_OK`. | `LOBBY_OK` lleva el estado descrito al final. Después llegan los avisos de esa partida. Un segundo pedido devuelve el estado actual. Un usuario nuevo recibe `SIN_SALA` si todavía no hay partida o `SALA_CERRADA` si las compras cerraron. Sin ingreso previo recibe `FUERA_DE_ORDEN`. |

## 4. Comprar cartones

Solo un miembro de una sala en espera puede solicitar la compra.

```mermaid
sequenceDiagram
    participant C as Cliente
    participant S as Servidor
    C->>S: COMPRAR_CARTONES
    alt Compra aceptada
        S-->>C: CARTONES_ASIGNADOS
        S-->>C: ACTUALIZAR_SALDO
    else Compra rechazada
        S-->>C: ERROR
    end
```

| Mensaje de entrada o aviso | Respuesta o efecto |
| --- | --- |
| `COMPRAR_CARTONES {partidaId, operacionId, cantidad}`. `cantidad` es un entero de 1 a 4. | `CARTONES_ASIGNADOS {partidaId, operacionId, cartones}` y luego el saldo privado. Códigos de rechazo: `COMPRA_CERRADA`, `LIMITE_CARTONES`, `SALDO_INSUFICIENTE` o `DATOS_INVALIDOS`. Cada jugador recibe solo sus cartones. |

## 5. Comunicar el inicio

El administrador inicia la partida. El servidor avisa a todos sus miembros conectados y cierra las compras.

```mermaid
sequenceDiagram
    participant C as Cliente
    participant S as Servidor
    S-->>C: INICIO_JUEGO
    C->>C: Mostrar la modalidad
```

| Mensaje de entrada o aviso | Respuesta o efecto |
| --- | --- |
| `INICIO_JUEGO {partidaId, modalidad}`. | Aviso sin respuesta. La fase cambia de `ESPERA` a `EN_JUEGO`. |

## 6. Comunicar cada bola

Cada bola tiene un turno consecutivo que empieza en 1. Todos los clientes de la partida reciben el mismo turno y número.

```mermaid
sequenceDiagram
    participant C as Cliente
    participant S as Servidor
    S-->>C: BOLITA con turno y número
    C->>C: Actualizar tablero y marcado local
```

| Mensaje de entrada o aviso | Respuesta o efecto |
| --- | --- |
| `BOLITA {partidaId, turno, numero}`. | Aviso sin respuesta. Un turno ya recibido se ignora. Si falta un turno, el cliente consulta el estado con `ENTRAR_LOBBY`. Marcar una casilla, a mano o a los 10 segundos, es una acción local. |

## 7. Cantar y anunciar bingo

El canto manual y el automático viajan con el mismo tipo de mensaje. El cliente envía el serial de su cartón.

```mermaid
sequenceDiagram
    participant C as Cliente
    participant S as Servidor
    C->>S: CANTAR_BINGO
    alt Canto válido
        S-->>C: GANADOR para la partida
    else Canto inválido
        S-->>C: BINGO_INVALIDO solo al solicitante
    end
```

| Mensaje de entrada o aviso | Respuesta o efecto |
| --- | --- |
| `CANTAR_BINGO {partidaId, operacionId, serial}`. | `GANADOR {partidaId, id, serial, premio}` se difunde a los miembros. `BINGO_INVALIDO {partidaId, operacionId, motivo}` es privado. Un canto aceptado recibe como resultado el anuncio del ganador. |

## 8. Enviar el saldo

El servidor envía el total al dueño de la cuenta después de un cobro, un pago o un ajuste.

```mermaid
sequenceDiagram
    participant C as Cliente
    participant S as Servidor
    S-->>C: ACTUALIZAR_SALDO
    C->>C: Sustituir el saldo mostrado
```

| Mensaje de entrada o aviso | Respuesta o efecto |
| --- | --- |
| `ACTUALIZAR_SALDO {saldo}`. `saldo` es un número. | Aviso privado sin respuesta. El cliente sustituye el valor anterior por el total recibido. |

## 9. Comunicar el fin de la partida

El fin explícito permite cerrar la partida también cuando se cancela o se agotan las bolas.

```mermaid
sequenceDiagram
    participant C as Cliente
    participant S as Servidor
    opt Hay premio
        S-->>C: GANADOR
        S-->>C: ACTUALIZAR_SALDO solo al ganador
    end
    S-->>C: FIN_PARTIDA para todos
```

| Mensaje de entrada o aviso | Respuesta o efecto |
| --- | --- |
| `FIN_PARTIDA {partidaId, motivo}`. Motivos propuestos: `BINGO`, `CANCELADA` y `SIN_BOLAS`. | La fase pasa a `FINALIZADA`. El cliente deja de aceptar compras y cantos. Si el usuario quiere entrar a una nueva partida, pide acceso de nuevo cuando el administrador abra la sala. |

## 10. Salir o recuperar la conexión

Al salir, el cliente cierra TLS y TCP. Ante un corte, ambos lados descartan el socket. El servidor libera la sesión al detectar el cierre, pero conserva el estado de la partida. Una reconexión recibe un socket nuevo.

```mermaid
sequenceDiagram
    participant C as Cliente
    participant S as Servidor
    C--xS: Cierre o corte detectado
    opt El jugador vuelve
        C->>S: Nueva conexión TLS y SALUDO
        S-->>C: SALUDO_OK
        C->>S: LOGIN
        S-->>C: LOGIN_OK
        C->>S: ENTRAR_LOBBY
        S-->>C: LOBBY_OK con el estado recuperado
    end
```

| Mensaje de entrada o aviso | Respuesta o efecto |
| --- | --- |
| Cierre del socket. No hay mensaje JSON de salida. | Si el jugador ya pertenecía a la partida, puede recuperar sus cartones, bolas y saldo durante el juego y consultar el resultado hasta que se abra la siguiente sala. Si otro socket de su cuenta sigue activo, rige `SESION_ACTIVA`. |

## Datos para entrar o volver al lobby

La sesión pasa por estos estados en orden: conexión segura, saludo aceptado, usuario identificado y miembro del lobby. El servidor toma la identidad del socket autenticado para cada compra y canto. Hasta aceptar `ENTRAR_LOBBY`, no envía números ni resultados a ese socket. La pantalla pasa al juego al recibir `INICIO_JUEGO`; una reconexión puede llegar directamente a una partida ya iniciada.

`LOBBY_OK` devuelve el estado en el momento de aceptar la solicitud. El servidor prepara ese estado y registra al jugador para los avisos en el mismo paso. Así, la siguiente bola llega después de la respuesta y ninguna queda entre la consulta y el registro.

| Campo | Contenido |
| --- | --- |
| `partidaId`, `fase` | Identificador de texto único para la partida y fase: `ESPERA`, `EN_JUEGO` o `FINALIZADA`. |
| `modalidad` | Valor de `TipoJuego`. Puede ser `null` mientras el administrador decide. |
| `saldo`, `cartones` | Saldo y lista de cartones del jugador autenticado. Cada cartón lleva `serial`, `numeros` y `marcados` (matrices de 5 × 5, con centro libre). |
| `bolas` | Lista de números en orden de salida. Su longitud indica el último turno. Al reconectar, se reconstruyen las marcas a partir de esa lista y se cancelan temporizadores anteriores. |
| `ganadores`, `motivoFin` | Lista de resultados con los campos de `GANADOR` y motivo de cierre. Antes del resultado, la lista está vacía y el motivo es `null`. |

**Compra o canto sin respuesta.** El cliente genera un `operacionId` único por operación y conserva los datos enviados. Si pierde la respuesta, vuelve a entrar y consulta la misma partida. Al repetir el mismo identificador y contenido, el servidor devuelve el resultado privado previamente registrado para ese jugador, sin repetir cobros, premios ni avisos públicos. Reutilizar el identificador con otros datos devuelve `OPERACION_DISTINTA`. El reconocimiento de reintentos se limita a esa partida, mientras el servidor conserve su estado. Tras un reinicio sin recuperación o un cambio de partida, el cliente no reenvía operaciones anteriores.

[Tipos de mensaje actuales](comun/src/main/java/com/bingo/comun/protocolo/TipoMensaje.java) · [Envoltura JSON](comun/src/main/java/com/bingo/comun/protocolo/Mensaje.java) · [Modelos](comun/src/main/java/com/bingo/comun/modelo)
