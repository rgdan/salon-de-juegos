# Flujo del frontend

[Proyecto](../../README.md) · [Frontend](../frontend.md) · [Componentes](componentes.md)

### 1. Acceso y perfil

Next.js comprueba la sesión antes de mostrar el salón. El proveedor de perfil consulta `GET /me/` con el token de Supabase y comparte nick, idioma y experiencia con la interfaz.
### 2. Ingreso a una sesión

El formulario de creación envía el plan ordenado de rondas. El de ingreso envía el código. Ambos abren la misma pantalla con el ID que devuelve Django. El anfitrión ve la sala de espera hasta que la consulta de sesión devuelve el estado activo.
### 3. Jugada

El adaptador convierte las celdas y acciones disponibles del API en controles de `Board`. Al pulsar uno, [use-session.ts](../../frontend/app/sessions/%5Bid%5D/use-session.ts) envía la acción junto con la revisión visible y bloquea nuevos envíos mientras espera. La respuesta reemplaza la proyección que usa el tablero.
### 4. Sincronización

SWR consulta cada 2 segundos en espera o en juego, y cada 10 segundos cuando la sesión está suspendida. Al volver a la pestaña o reconectar, vuelve a consultar. Las sesiones terminadas o canceladas dejan de consultar periódicamente. Si el API rechaza una revisión vencida, el cliente solicita el estado nuevo sin repetir la jugada.

## Tablero y reglas

Los adaptadores de [Memoria y Conecta N](../../frontend/games/) traducen símbolos y acciones para el mismo tablero. Django decide el turno, la validez de la jugada y el resultado.

### Memoria configurable

Cada ronda de Memoria empieza en 3 × 4. El anfitrión puede elegir de 3 a 6 filas y columnas. Si el total de cartas es impar, el formulario muestra el motivo y bloquea la creación. Al cambiar de juego o reordenar el plan, cada ronda conserva sus opciones.

Ambos jugadores ven el tamaño y los conteos calculados a partir de `round.board.rows` y `round.board.columns`. Esto también funciona con planes clásicos de 6 y 8 parejas. La interfaz cuenta las filas y columnas desde 1.

Las cartas ocultas muestran `?` y su nombre accesible solo indica posición y estado. Al revelar una carta, el foco permanece sobre ella. Tab avanza a la siguiente acción disponible. La región `aria-live` anuncia las cartas recién reveladas o emparejadas y se limpia al ocultar el par fallido.

#### Prueba manual con dos cuentas y NVDA

1. Abrí dos navegadores con cuentas distintas. En el primero, probá 5 × 5 y comprobá que se bloquee el envío. Corregí a 5 × 6, añadí Memoria 6 × 6 y dejá Conecta N al final. Compartí el código con la segunda cuenta.
2. Activá NVDA en el navegador del jugador con turno. Con Tab, llegá a una carta oculta. Comprobá que no se escuche su identidad. Usá Enter o Espacio y escuchá la posición, el estado, el color y el símbolo. Esperá varios ciclos de actualización sin jugar.
3. Suspendé con una carta visible y reanudá. Compará posición y turno en ambas ventanas. Repetí con dos cartas distintas y usá la cuenta del rival para ocultarlas. Verificá que el foco vuelva al tablero y que las cartas ocultas vuelvan a leerse sin identidad.
4. Al encontrar una pareja, comprobá que se anuncie la coincidencia. Avanzá desde la cuenta anfitriona. En 6 × 6 verificá que se distingan los ocho símbolos y las diez letras, también en una pantalla angosta. Terminá la sesión y compará los puntos con los perfiles.

Una inspección del árbol de accesibilidad permite comprobar nombres y estados. La pronunciación, posibles interrupciones y repeticiones entre el foco y los anuncios requieren escuchar el lector de pantalla.
