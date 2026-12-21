# Backend

[← Volver al proyecto](../README.md)

Django sirve el API desde `backend/`. Supabase aloja PostgreSQL y gestiona la autenticación de los jugadores.

## Configuración local

Usa Python 3.12 o 3.13. Desde la raíz del repositorio:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Edita `backend/.env` con los valores de desarrollo.

| Variable | Valor local |
| --- | --- |
| `SECRET_KEY` | Genera una clave Django para tu entorno local. |
| `DEBUG` | `True` para desarrollo. |
| `DATABASE_URL` | URI del **Session pooler** de Supabase en el puerto 5432 con `sslmode=require`. |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:3000` |

Genera la clave y guárdala en tu archivo `.env`.

```bash
python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'
```

Para obtener la URL de Postgres, abre **Connect → Direct → Session pooler** en el proyecto de Supabase. Si el equipo ya configuró el proyecto de desarrollo, pide la URI al responsable por el canal privado de credenciales. Para la demo, el proveedor Email de Supabase debe tener habilitado el registro y desactivado **Confirm email**. [Conexión a Supabase](https://supabase.com/docs/guides/database/connecting-to-postgres) · [Configuración de Auth](https://supabase.com/docs/guides/auth/general-configuration)

## Arranque y verificación

```bash
python manage.py check
python manage.py migrate
python manage.py runserver
```

En otra terminal, comprueba la respuesta del API.

```bash
curl -fsS http://localhost:8000/api/v1/health/
```

La respuesta esperada es `{"status":"ok"}`. El resultado de `migrate` comprueba la conexión a Postgres.

## Contrato HTTP

El contrato v1 vive en [`docs/api/openapi.yaml`](api/openapi.yaml) y se escribe a mano. Las rutas cuelgan de `/api/v1/` y exigen `Authorization: Bearer <token>`.

| Ruta | Uso |
| --- | --- |
| `GET/PATCH /me/` | Perfil: nick, idioma, puntos y nivel |
| `GET/POST /sessions/` | Mis sesiones y alojar una sesión |
| `POST /sessions/join/` | Unirse con un código |
| `GET /sessions/{id}/` | Leer la sesión |
| `POST /sessions/{id}/moves/` | Enviar una jugada con la `revision` vista |
| `POST /sessions/{id}/actions/` | Suspender, reanudar, cancelar o avanzar |

Las vistas solo enrutan y transforman HTTP. Las decisiones de aplicación y de juego pasan por los servicios de `backend/api/services.py`, que se eligen con `API_PROFILE_SERVICE` y `API_SESSION_SERVICE` en `settings.py`. Mientras una historia no conecte el suyo, la ruta responde `501 not_implemented`.

## Sesiones y ciclo de vida

Las sesiones se guardan en Postgres con tres tablas: `GameSession` (código único, estado, fase, `revision` y plan), `SessionParticipant` (asiento 0 o 1, con restricciones que impiden un tercer jugador) y `GameRound` (cada partida, con su versión de motor y su estado interno). El marcador no se guarda: se calcula desde los resultados de las partidas terminadas.

Para aplicar las migraciones usa el **Session pooler** (puerto 5432), como se indica arriba.

```bash
python manage.py migrate
```

La migración `0002` activa Row Level Security sin políticas y revoca los permisos de `anon` y `authenticated`. Así el estado privado de las partidas no se puede leer con la llave pública de Supabase; Django entra con el rol `postgres`, que no se ve afectado.

| Acción | Quién | Desde → hasta |
| --- | --- | --- |
| `suspend` | cualquier participante | activa → suspendida |
| `resume` | cualquier participante | suspendida → activa |
| `advance` | solo el anfitrión | activa entre partidas → activa en la siguiente partida |
| `cancel` | cualquier participante; solo el anfitrión si está en espera | espera, activa o suspendida → cancelada (terminal) |

Suspender y reanudar no tocan la fase, la partida actual ni su estado, por eso al reanudar vuelven exactos el turno, el tablero, el marcador y, en Memoria, una carta revelada o un par pendiente.

Todo cambio sobre una sesión pasa por `locked_session` (`backend/api/sessions/transactions.py`): bloquea la fila, comprueba acceso y `revision`, y sube la `revision` al confirmar. Dos cambios simultáneos dejan un único estado y el otro recibe `409 stale_revision`. Las jugadas y el avance usan la misma función.

El tablero de cada ronda lo entrega el motor registrado en `backend/api/engines.py` por juego y versión. Mientras un motor no esté registrado, leer una sesión con partida en curso responde `501 not_implemented`.

## Jugadas y motores de juego

`POST /api/v1/sessions/{id}/moves/` recibe la jugada y la `revision` que el cliente vio. Dentro de `locked_session` el servicio (`backend/api/sessions/moves.py`) carga el estado desde la base, nunca desde el cliente, y comprueba en este orden:

1. participante de la sesión (`403`) y revisión vigente (`409 stale_revision`);
2. sesión activa (`409 session_not_active`) y fase de juego (`409 conflict` entre partidas);
3. partida sin terminar y turno de quien juega (`422 invalid_move`, `422 not_your_turn`);
4. reglas del juego, que valida el motor (`422 invalid_move`, `422 column_full`...).

Si algo falla, la transacción se revierte y el estado y la revisión anteriores se conservan. Si todo sale bien, se guarda el estado nuevo, sube la revisión y se devuelve la proyección visible para quien jugó. El turno y el fin de partida se leen de `project`, así que ningún motor puede olvidarse de validarlos.

### Resultados, experiencia y avance (SDJ-17)

Cuando una jugada lleva al motor a `step: "over"`, `sessions/progression.py` guarda el estado final, el resultado y la fecha de cierre de la ronda. En la misma transacción acredita a cada perfil los puntos de `round.result.points` (3 por victoria, 1 por empate y 0 por derrota). Crea los perfiles que falten y los actualiza en orden de `user_sub` mediante incrementos atómicos. Si falla la operación, se revierte también la jugada.

El marcador de sesión (`scores`) suma únicamente las rondas terminadas. En Memoria, `round.score` cuenta las parejas encontradas. Suspender, reanudar o volver a consultar una sesión conserva los puntos. Cancelar deja fuera la ronda inconclusa y conserva las anteriores. La lectura de tableros antiguos no acredita experiencia.

Si queda otra partida, la sesión sigue activa en `between_rounds`. La proyección incluye el resultado de la ronda y el nombre del próximo juego en `next_game`. El anfitrión envía `{"type":"advance","revision":18}` a `POST /api/v1/sessions/{id}/actions/`, sustituyendo 18 por la revisión actual. Django inicializa la ronda siguiente desde el plan y vuelve a `playing`. Un invitado recibe `403 forbidden` y repetir una revisión ya aplicada devuelve `409 stale_revision`.

La última jugada del plan cierra la sesión automáticamente con `status: "finished"` y `phase: null`. El resultado de la última partida se conserva en `round.result`. El resultado general en `result` depende de los puntos acumulados y puede ser un empate. Cada jugador consulta su experiencia y nivel en `GET /api/v1/me/`.

### Dónde se registra un motor adicional

Un motor es una clase con tres funciones (`Engine` en `backend/api/engines.py`), sin acceso a la base ni a HTTP:

| Función | Qué hace |
| --- | --- |
| `start(config)` | Estado inicial de la partida con la configuración elegida. |
| `apply(state, config, seat, action)` | Aplica la jugada y devuelve el estado nuevo; rechaza con `ApiError` lo que las reglas no permitan. |
| `project(state, config, viewer_seat)` | Devuelve solo lo que ese jugador puede ver (en Memoria, una carta oculta no lleva color ni símbolo) con `turn`, `step` y `available_actions`. |

Se registra en **un solo lugar**, `backend/api/games/__init__.py`, dentro de `register_engines()`, que se ejecuta al arrancar Django:

```python
engines.register("memory", "1", MemoryEngine())
```

El identificador del juego debe coincidir con el `game` del contrato. Para cambiar las reglas se registra otra versión (`"2"`): las partidas nuevas usan la vigente y las que están en curso conservan la suya, porque cada `GameRound` guarda su `game` y `engine_version`. `start_round` (`backend/api/sessions/rounds.py`) crea la partida con el motor vigente. No hay que tocar vistas, servicios ni el contrato.

Mientras un juego no tenga motor registrado, jugarlo responde `501 not_implemented`. Están registrados 4 en Línea y Memoria, ambos en versión `1`.

Memoria usa 6 pares (3 × 4) u 8 pares (4 × 4). Un fallo deja ambas cartas visibles en `hide_pending` hasta que el siguiente jugador envía `hide_pair`. El marcador de la ronda cuenta pares y el resultado otorga los puntos de sesión definidos en OpenAPI.

Pendiente de coordinación visual: el adaptador de Memoria muestra los nombres de los símbolos como texto. El tablero aplica el color directamente en CSS, donde `amber` (estrella en los ejemplos de la API) requiere una equivalencia a un color válido.

### Motor de 4 en Línea

`backend/api/games/connect4.py`, registrado como `connect4` versión `1`. Tablero de 6 filas × 7 columnas; la fila `0` es la de arriba.

- **Jugada:** `{"type": "drop", "column": n}`. La ficha cae a la casilla libre más baja de la columna. Cualquier otro campo (por ejemplo `row`), una columna que no sea un entero entre 0 y 6, o una acción distinta de `drop` se rechaza con `422 invalid_move`; una columna llena, con `422 column_full`. El estado anterior se conserva.
- **Turnos:** empieza el asiento 0 (anfitrión) y se alterna. El turno lo valida el servicio de jugadas, igual que para cualquier motor.
- **Resultado:** gana quien primero junta 4 o más fichas seguidas en horizontal, vertical o cualquiera de las dos diagonales. Si el tablero se llena sin ganador, es empate. La victoria se comprueba antes que el empate, así que una jugada que llena el tablero y alinea cuatro es victoria. El resultado propuesto es 3 puntos por victoria, 1 por empate y 0 por derrota. Al terminar, la proyección trae `step: "over"` y `turn: null`, y no se aceptan más jugadas.
- **Estilo de fichas** (`config.tokens`, se guarda con la partida): `sun_moon` (asiento 0 sol ámbar, asiento 1 luna índigo) o `circle_diamond` (asiento 0 círculo rojo, asiento 1 rombo morado). Cada ficha lleva color y símbolo para distinguirla sin depender del color.

## Despliegue

En Vercel, usa `backend/` como **Root Directory**. Configura la clave Django y la URI de Postgres en las variables privadas del proyecto, establece `DEBUG=False` y agrega el hostname del API a `ALLOWED_HOSTS`. En `CORS_ALLOWED_ORIGINS`, agrega el origen HTTPS del frontend sin barra final. Para Vercel Functions usa el **Transaction pooler**, desactiva los prepared statements en el driver y los cursores de servidor en Django en esa conexión. Para aplicar migraciones desde tu terminal, usa la conexión del entorno correspondiente en modo sesión. [Conexiones a Supabase](https://supabase.com/docs/guides/database/connecting-to-postgres) · [Django con un pool transaccional](https://docs.djangoproject.com/en/5.2/ref/databases/#transaction-pooling-and-server-side-cursors)
