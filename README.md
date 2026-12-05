# Bingo en red · Contrato de comunicación

```mermaid
flowchart TD
    A["1. Iniciar sesión"] -->|Aceptada| B["2. Comprar cartones"]
    A -->|Rechazada| A
    B -->|Compra aceptada| F["6. Actualizar el saldo"]
    B -->|Espera al administrador| D["3. Anunciar el inicio"]
    D --> E["4. Anunciar una bola"]
    E -->|Falta completar la figura| E
    E -->|Se completa la figura| G["5. Cantar y validar bingo"]
    G -->|Canto inválido| E
    G -->|Premio confirmado| F
```

Hay **6 procesos de comunicación** que usan los **12 tipos de mensaje** del módulo `comun`. Un proceso puede usar varios mensajes. Por ejemplo, para ingresar se envía `LOGIN` y se recibe `LOGIN_OK` o `LOGIN_ERROR`.

**Estado del contrato.** La rama `Red` ya define los nombres de los mensajes, su envoltura JSON y los modelos de datos. Las dos aplicaciones muestran pantallas iniciales. Las entradas, respuestas y secuencias de las siguientes fichas son la propuesta para implementar la comunicación por TCP.

| Proceso | Quién lo inicia |
| --- | --- |
| [1. Iniciar sesión](#proceso-1) | Cliente |
| [2. Comprar cartones](#proceso-2) | Cliente |
| [3. Anunciar el inicio](#proceso-3) | Servidor |
| [4. Anunciar una bola](#proceso-4) | Servidor |
| [5. Cantar y validar bingo](#proceso-5) | Cliente |
| [6. Actualizar el saldo](#proceso-6) | Servidor |

## Formato de un mensaje

`tipo` contiene un valor de `TipoMensaje`. Si hay datos, `payload` es un **texto que contiene JSON**. Por eso aparecen comillas escapadas en el mensaje que viaja por la red. Por ejemplo, si sale el 7:

```json
{"tipo":"BOLITA","payload":"{\"numero\":7}"}
```

En Java, `Mensaje.crear(tipo, datos).aJson()` prepara el mensaje. Quien lo recibe usa `Mensaje.desdeJson(linea)` y `obtenerDatos(...)` para leer los datos. Si se llama a `Mensaje.crear(tipo)` sin datos, Gson omite `payload`. Para distinguir un mensaje del siguiente en TCP, proponemos enviar cada uno en una línea UTF-8 terminada en un salto de línea.

<a id="proceso-1"></a>

## 1. Iniciar sesión

```mermaid
sequenceDiagram
    participant C as Cliente
    participant S as Servidor
    C->>S: LOGIN
    alt Datos válidos
        S-->>C: LOGIN_OK
    else Ingreso rechazado
        S-->>C: LOGIN_ERROR
    end
```

| Campo | Contrato propuesto |
| --- | --- |
| Cuándo ocurre | El jugador se identifica al conectarse. |
| Mensaje y datos | `LOGIN` · `id` y `clave`, ambos cifrados (textos). |
| Resultado | `LOGIN_OK` · `id`, `nombre` y `saldo` del jugador. `LOGIN_ERROR` · `motivo` si falla el ingreso. |

<a id="proceso-2"></a>

## 2. Comprar cartones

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

| Campo | Contrato propuesto |
| --- | --- |
| Cuándo ocurre | El jugador entra a la partida antes del primer sorteo. |
| Mensaje y datos | `COMPRAR_CARTONES` · `cantidad` (entero). Entre 1 y 4 cartones en total por jugador. |
| Resultado | `CARTONES_ASIGNADOS` · lista de objetos `Carton`. Si falta saldo, se excede el límite o la partida ya empezó, `ERROR` con `motivo`. |

<a id="proceso-3"></a>

## 3. Anunciar el inicio

```mermaid
sequenceDiagram
    participant C as Cliente
    participant S as Servidor
    S->>S: El administrador inicia la partida
    S-->>C: INICIO_JUEGO
    C->>C: Mostrar la modalidad
```

| Campo | Contrato propuesto |
| --- | --- |
| Cuándo ocurre | El administrador elige la figura ganadora e inicia la partida desde el servidor. |
| Mensaje y datos | `INICIO_JUEGO` · `modalidad` (uno de los valores de `TipoJuego`). |
| Resultado | Cada cliente muestra la figura que debe completar. |

<a id="proceso-4"></a>

## 4. Anunciar una bola

```mermaid
sequenceDiagram
    participant C as Cliente
    participant S as Servidor
    S->>S: Sortear un número
    S-->>C: BOLITA
    alt El jugador marca a tiempo
        C->>C: Marcar la casilla
    else Pasan 10 segundos
        C->>C: Marcar las coincidencias pendientes
    end
```

| Campo | Contrato propuesto |
| --- | --- |
| Cuándo ocurre | El administrador pulsa el botón de sorteo. |
| Mensaje y datos | `BOLITA` · `numero` (entero). El servidor elige un número que aún no haya salido. |
| Resultado | Los clientes muestran el número. Si pasan 10 segundos, cada cliente marca las casillas pendientes de sus cartones. |

<a id="proceso-5"></a>

## 5. Cantar y validar bingo

```mermaid
sequenceDiagram
    participant C as Cliente
    participant S as Servidor
    C->>S: CANTAR_BINGO
    alt Cartón ganador
        S-->>C: GANADOR para los jugadores
        S-->>C: ACTUALIZAR_SALDO para quien cobra
    else El cartón no cumple
        S-->>C: BINGO_INVALIDO para quien cantó
    end
```

| Campo | Contrato propuesto |
| --- | --- |
| Cuándo ocurre | El jugador completa la figura y canta, o el cliente canta automáticamente al vencer el plazo de 10 segundos. Falta acordar desde qué momento se cuenta ese plazo. |
| Mensaje y datos | `CANTAR_BINGO` · `serial` del cartón (texto). |
| Resultado | `GANADOR` · `id`, `serial` y `premio` para anunciar el resultado. `BINGO_INVALIDO` · `motivo`, solo para quien cantó. El servidor revisa dueño, figura y bolas cantadas. |

<a id="proceso-6"></a>

## 6. Actualizar el saldo

```mermaid
sequenceDiagram
    participant C as Cliente
    participant S as Servidor
    S->>S: Registrar el movimiento
    S-->>C: ACTUALIZAR_SALDO
    C->>C: Mostrar el nuevo saldo
```

| Campo | Contrato propuesto |
| --- | --- |
| Cuándo ocurre | Se confirma una compra, se paga un premio o el administrador ajusta el saldo. |
| Mensaje y datos | `ACTUALIZAR_SALDO` · `saldo` (número), con el total después del movimiento. |
| Resultado | Solo el jugador afectado actualiza el saldo que ve en pantalla. |

## Datos compartidos

| Nombre en Java | Datos |
| --- | --- |
| `Carton` | `serial` (texto), `numeros` (matriz de 5 × 5 enteros) y `marcados` (matriz de 5 × 5 valores verdadero/falso). El centro es libre: vale 0 y empieza marcado. |
| `TipoJuego` | `LINEA_HORIZONTAL`, `LINEA_VERTICAL`, `DIAGONAL`, `CUATRO_ESQUINAS` o `CARTON_LLENO`. |
| `Usuario` | `id`, `nombre` y `telefono` son textos, `saldo` es un número y `esAdmin` indica si es administrador. Cada mensaje incluye solo los datos indicados en su ficha. |

El error general `ERROR` comunica un rechazo que no tiene mensaje propio. Proponemos un campo `motivo` con una explicación breve. El ingreso y la validación de bingo tienen sus propios rechazos, `LOGIN_ERROR` y `BINGO_INVALIDO`.

[Tipos de mensaje](comun/src/main/java/com/bingo/comun/protocolo/TipoMensaje.java) · [Formato JSON](comun/src/main/java/com/bingo/comun/protocolo/Mensaje.java) · [Modelos](comun/src/main/java/com/bingo/comun/modelo)
