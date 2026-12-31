# Flujo del backend

[Proyecto](../../README.md) · [Backend](../backend.md) · [Componentes](componentes.md)

### 1. Autenticación y entrada

Django REST Framework verifica el token de Supabase, obtiene el `sub` del jugador y valida el JSON. La vista entrega al servicio el actor autenticado y los datos validados.
### 2. Estado y reglas

Para una jugada, [transactions.py](../../backend/api/sessions/transactions.py) bloquea la fila de la sesión en PostgreSQL y comprueba el asiento y la revisión. [moves.py](../../backend/api/sessions/moves.py) carga la ronda guardada, comprueba el turno e invoca el motor de esa versión con la acción recibida.
### 3. Persistencia

La transacción guarda el nuevo estado y aumenta la revisión. Si termina una ronda, [progression.py](../../backend/api/sessions/progression.py) guarda su resultado y acredita experiencia en la misma transacción. Un error revierte el cambio.
### 4. Respuesta

[sessions/projection.py](../../backend/api/sessions/projection.py) arma la vista del participante y los serializadores de salida definen qué campos llegan al navegador. El orden de las cartas de Memoria queda en el estado privado.

## Sesiones y almacenamiento

| Modelo | Qué guarda |
| --- | --- |
| `GameSession` | Código único, plan de rondas, estado, fase y revisión. |
| `SessionParticipant` | Identidad y asiento de cada jugador. |
| `GameRound` | Juego, versión de motor, configuración, estado privado y resultado. |
| `PlayerProfile` | Nick, idioma y experiencia asociados al `sub` de Supabase. |

[admission.py](../../backend/api/sessions/admission.py) crea la sala en espera y bloquea su fila al admitir al segundo jugador. Ese ingreso inicia la primera ronda. Con `mode: solo`, la creación ocupa el segundo asiento con el rival automático (participante reservado `automatic`, sin perfil) e inicia la primera ronda de inmediato; el código no se muestra y nadie puede ingresar. Tras cada jugada humana, [automatic.py](../../backend/api/sessions/automatic.py) responde dentro de la misma transacción con la estrategia de [connect4_auto.py](../../backend/api/games/connect4_auto.py): gana si puede, bloquea una victoria inmediata del rival, evita regalarla y prefiere el centro. No hay turno pendiente del rival, así que suspender, reanudar y recargar no necesitan lógica adicional. Solo existe estrategia para Conecta N, por eso el modo individual rechaza Memoria. El rival no acumula puntos en ningún perfil. [lifecycle.py](../../backend/api/sessions/lifecycle.py) suspende, reanuda, cancela y permite al anfitrión avanzar. Suspender conserva la fase y el estado de la ronda. Cancelar deja la ronda inconclusa fuera del marcador, que se calcula a partir de las rondas terminadas.
