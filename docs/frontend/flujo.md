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

Los adaptadores de [Memoria y 4 en Línea](../../frontend/games/) traducen símbolos y acciones para el mismo tablero. Django decide el turno, la validez de la jugada y el resultado.
