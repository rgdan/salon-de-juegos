# API y motores

[Proyecto](../../README.md) · [Backend](../backend.md) · [Componentes](componentes.md)

El [contrato OpenAPI](../api/openapi.yaml) define campos, estados y códigos de error. Los [ejemplos JSON](../api/examples/) muestran solicitudes y respuestas. Las rutas llevan el prefijo `/api/v1/` y requieren `Authorization: Bearer <token>`, salvo `health/`.

## Endpoints

| Método y ruta | Uso |
| --- | --- |
| `GET health/` | Comprobar que Django responde. |
| `GET / PATCH me/` | Leer el perfil o cambiar nick e idioma. |
| `GET / POST sessions/` | Listar sesiones propias o crear una, con `mode` opcional: `two_players` (por defecto) o `solo`. |
| `POST sessions/join/` | Ingresar con un código. |
| `GET sessions/{id}/` | Leer la proyección de un participante. |
| `POST sessions/{id}/moves/` | Enviar una acción de juego con `revision`. |
| `POST sessions/{id}/actions/` | Suspender, reanudar, avanzar o cancelar con `revision`. |

## Motores

Cada motor implementa `start(config)`, `apply(state, config, seat, action)` y `project(state, config, viewer_seat)`. [games/__init__.py](../../backend/api/games/__init__.py) registra los motores por juego y versión. Una ronda guardada se lee con la versión que la creó. Un juego nuevo también requiere validar su configuración y acciones, actualizar el contrato y conectar un adaptador de frontend.

### Memoria

La versión 1 acepta dos formatos de configuración excluyentes en [el plan de rondas](../api/examples/create-session-request.json).

| Configuración | Tablero |
| --- | --- |
| `{"rows": 5, "columns": 6}` | 30 cartas y 15 parejas. Cada dimensión debe ser un entero de 3 a 6 y al menos una debe ser par. |
| `{"pairs": 6}` o `{"pairs": 8}` | Planes clásicos de 3 × 4 o 4 × 4, respectivamente. |

El servidor rechaza con `400 bad_request` los formatos mezclados, las dimensiones incompletas y los totales impares. La posición privada se calcula como `row * columns + column`, con coordenadas desde cero. Al reanudar, se usan la configuración y el orden de cartas guardados en la ronda.

En la [proyección personalizada](../api/examples/session-memory-custom.json), cada carta oculta tiene `appearance: null` y `seat: null`. Las cartas visibles se reconocen por color y símbolo. Las ocho parejas originales conservan sus índices y las diez adicionales usan `letter_a` a `letter_h`, `letter_j` y `letter_k`. El marcador de la ronda cuenta parejas. La experiencia se acredita una vez al terminar, según el resultado de la partida.

### Conecta N

El tablero de Conecta N usa `rows` y `columns` (de 3 a 20, por defecto 6 × 7) y `to_win`, la cantidad de fichas consecutivas para ganar. El objetivo admite enteros desde 3 hasta la dimensión más larga; por defecto es 4 cuando cabe y 3 en un tablero de 3 × 3. El motor detecta cadenas horizontales, verticales y diagonales, y las rondas anteriores conservan su objetivo de cuatro fichas.
