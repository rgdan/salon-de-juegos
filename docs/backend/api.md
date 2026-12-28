# API y motores

[Proyecto](../../README.md) · [Backend](../backend.md) · [Componentes](componentes.md)

El [contrato OpenAPI](../api/openapi.yaml) define campos, estados y códigos de error. Los [ejemplos JSON](../api/examples/) muestran solicitudes y respuestas. Las rutas llevan el prefijo `/api/v1/` y requieren `Authorization: Bearer <token>`, salvo `health/`.

## Endpoints

| Método y ruta | Uso |
| --- | --- |
| `GET health/` | Comprobar que Django responde. |
| `GET / PATCH me/` | Leer el perfil o cambiar nick e idioma. |
| `GET / POST sessions/` | Listar sesiones propias o crear una. |
| `POST sessions/join/` | Ingresar con un código. |
| `GET sessions/{id}/` | Leer la proyección de un participante. |
| `POST sessions/{id}/moves/` | Enviar una acción de juego con `revision`. |
| `POST sessions/{id}/actions/` | Suspender, reanudar, avanzar o cancelar con `revision`. |

## Motores

Cada motor implementa `start(config)`, `apply(state, config, seat, action)` y `project(state, config, viewer_seat)`. [games/__init__.py](../../backend/api/games/__init__.py) registra los motores por juego y versión. Una ronda guardada se lee con la versión que la creó. Un juego nuevo también requiere validar su configuración y acciones, actualizar el contrato y conectar un adaptador de frontend.
