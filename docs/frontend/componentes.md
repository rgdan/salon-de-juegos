# Componentes del frontend

[Proyecto](../../README.md) · [Frontend](../frontend.md) · [Flujo](flujo.md)

| Componente | Archivos y responsabilidad |
| --- | --- |
| **Autenticación** | [app/login/](../../frontend/app/login/) inicia sesión, registra cuentas y solicita correos de recuperación con Supabase Auth. [auth/recovery/](../../frontend/app/auth/recovery/) canjea el enlace y [reset-password/](../../frontend/app/reset-password/) permite cambiar la contraseña. [proxy.ts](../../frontend/proxy.ts) y [lib/supabase/](../../frontend/lib/supabase/) manejan las cookies y los clientes de navegador y servidor. |
| **Idioma** | [lib/language.tsx](../../frontend/lib/language.tsx) elige ES o EN y carga [messages/](../../frontend/messages/). Los invitados guardan su idioma en el navegador y los jugadores autenticados lo guardan en su perfil. |
| **Cliente API** | [lib/api/client.ts](../../frontend/lib/api/client.ts) agrega la URL base y el token, envía JSON y convierte errores HTTP en códigos. [lib/api/sessions.ts](../../frontend/lib/api/sessions.ts) y [lib/api/profile.ts](../../frontend/lib/api/profile.ts) definen las operaciones y los tipos del contrato. |
| **Salón y sesiones** | [app/game-room.tsx](../../frontend/app/game-room.tsx) abre el salón. [components/sessions/](../../frontend/components/sessions/) reúne los formularios, la espera, los controles y resultados. [session-screen.tsx](../../frontend/app/sessions/%5Bid%5D/session-screen.tsx) presenta la sesión. |
| **Estado y jugadas** | [use-session.ts](../../frontend/app/sessions/%5Bid%5D/use-session.ts) conserva la proyección confirmada con SWR y envía acciones con su revisión. [games/](../../frontend/games/) adapta esa proyección a la vista de cada juego. |
| **Tablero** | [Board.tsx](../../frontend/components/Board.tsx) dibuja filas, columnas, celdas y controles. Recibe las acciones disponibles del adaptador. |
| **Perfil y preferencias** | [player-profile.tsx](../../frontend/components/player-profile.tsx) presenta un menú de perfil en la barra superior, edita el nick y el idioma y muestra los puntos y el nivel. [lib/player-profile.tsx](../../frontend/lib/player-profile.tsx) comparte el perfil y sus operaciones. |

## Estilos compartidos

La identidad visual se define en [globals.css](../../frontend/app/globals.css) con los tokens de Tailwind CSS. [Button](../../frontend/components/ui/button.tsx) utiliza el elemento HTML nativo y aplica variantes de estilo reutilizables.
