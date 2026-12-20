# SDJ-18 · Memoria por colores

**Pasaron las 11 pruebas unitarias y las 5 de integración.** Django ejecutó las 16 pruebas en 0,213 s. Las de integración utilizaron PostgreSQL 17.12 aislado. La base de pruebas y el contenedor se eliminaron al finalizar.

## Cómo reproducir los casos

Desde `backend/`, con el entorno virtual activo y `DATABASE_URL` apuntando exclusivamente a un PostgreSQL 17 temporal de Docker con permisos para crear la base de pruebas, ejecutar:

```powershell
python manage.py test api.test_memory api.test_memory_sessions --verbosity 2
```

No usar la conexión compartida. Las pruebas preparan dos participantes y una sesión activa directamente en la base de pruebas. Las coordenadas empiezan en cero. Solo durante las pruebas, el barajado se sustituye por una ordenación reproducible. En producción el servidor sigue usando `SystemRandom`.

Tablero privado de prueba de 6 pares:

| Fila / columna | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| 0 | círculo rojo | círculo rojo | triángulo azul | triángulo azul |
| 1 | cuadrado verde | cuadrado verde | estrella ámbar | estrella ámbar |
| 2 | rombo morado | rombo morado | cruz verde azulado | cruz verde azulado |

Cada caso comienza con una ronda nueva. La notación `(fila, columna)` representa una acción `reveal`.

## 1. Coincidencia

El asiento 0 revela `(0,0)` y `(0,1)`. Ambas cartas pasan a `matched` con `seat: 0`. El marcador queda 1–0, el turno sigue en 0 y quedan diez cartas disponibles. Volver a seleccionar una de las dos devuelve `invalid_move`.

Prueba: `test_match_scores_once_and_keeps_turn`.

## 2. Fallo y ocultamiento

El asiento 0 revela `(0,0)` y `(0,2)`. Los dos jugadores ven las cartas y el marcador sigue 0–0. El paso cambia a `hide_pending`. Solo el asiento 1 recibe la acción siguiente:

```json
{"type": "hide_pair"}
```

Al ejecutarla, ambas cartas se ocultan y el asiento 1 conserva el turno. Intentar revelar una tercera carta antes de ocultar el par devuelve `invalid_move`.

Prueba: `test_miss_requires_next_player_to_hide`.

## 3. Empate

1. El asiento 0 revela en orden `(0,0) (0,1) (0,2) (0,3) (1,0) (1,1)`. Suma tres pares.
2. Falla con `(1,2) (2,0)`. El asiento 1 ejecuta `hide_pair`.
3. El asiento 1 revela `(1,2) (1,3) (2,0) (2,1) (2,2) (2,3)`.

Extracto de la ronda final:

```json
{
  "step": "over",
  "turn": null,
  "available_actions": [],
  "score": [{"seat": 0, "points": 3}, {"seat": 1, "points": 3}],
  "result": {
    "outcome": "draw",
    "winner_seat": null,
    "points": [{"seat": 0, "points": 1}, {"seat": 1, "points": 1}]
  }
}
```

Prueba: `test_wins_draws_and_terminal_state`. También cubre 4–4 y victorias de ambos jugadores en los dos tamaños.

## 4. Salida pública

Primera jugada del asiento 0:

```json
{"revision": 0, "action": {"type": "reveal", "row": 0, "column": 0}}
```

Primeras dos celdas de `round.board.cells` para ambos participantes en revisión 1:

```json
[
  {"row": 0, "column": 0, "state": "revealed", "appearance": {"color": "red", "symbol": "circle"}, "seat": null},
  {"row": 0, "column": 1, "state": "hidden", "appearance": null, "seat": null}
]
```

La segunda carta pertenece al mismo par. Su identidad permanece oculta. Permutar las cartas aún ocultas deja idéntica la proyección de cada jugador.

Pruebas: `test_moves_persist_and_both_players_receive_public_cells` y `test_hidden_order_is_indistinguishable_for_both_players`.

## 5. Suspensión y reanudación

| Revisión resultante | Acción | Estado observado |
|---|---|---|
| 1 | Asiento 0 revela (0,0) | Una carta visible |
| 2 | Asiento 0 revela (0,2) | Fallo visible, turno 1 |
| 3 | Asiento 1 suspende | Sin acciones disponibles |
| 3 | Asiento 1 intenta ocultar | Rechazo `session_not_active`, revisión intacta |
| 4 | Asiento 1 reanuda | Mismas dos cartas y única acción `hide_pair` |
| 5 | Asiento 1 oculta el par | Doce cartas disponibles, turno 1 |

También se suspende con una sola carta visible y se completa el par al volver. En ambos escenarios se compara el estado privado recargado desde PostgreSQL y se verifica una única llamada al barajado.

Pruebas: `test_resume_with_hide_pending` y `test_resume_with_one_card_revealed`.

## Alcance

Se verificaron el motor y los servicios de sesiones. La prueba de compatibilidad prepara la segunda ronda del plan directamente y ejecuta una jugada real de 4 en Línea. El avance automático entre rondas, el navegador y la publicación en Jira quedan fuera de estas comprobaciones.
