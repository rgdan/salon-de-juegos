# Salón de Juegos de Mesa

Un salón web para dos jugadores. Aloja una sesión, comparte tu código y juega varias rondas consecutivas. El marcador se acumula entre rondas y la sesión se puede suspender y retomar más tarde.

| Juego | Objetivo |
| --- | --- |
| **Memoria de colores** | Encuentra pares de colores. |
| **4 en Línea** | Alinea cuatro fichas en horizontal, vertical o diagonal. |

Ambos juegos usan el mismo tablero con motores de reglas independientes. La interfaz está pensada para español e inglés.
## Arquitectura

<details>
<summary>Ver diagrama de arquitectura</summary>

<img width="1754" height="1240" alt="arquitectura-salon-de-juegos_page-0001" src="https://github.com/user-attachments/assets/42475635-5561-4165-9973-d33b68624d4c" />

</details>


## Interfaz

Capturas del frontend en escritorio y móvil. Las pantallas con sesión iniciada usan datos de ejemplo para mostrar el diseño.

<details>
<summary>Inicio de sesión</summary>

<img src="docs/frontend/capturas/acceso-escritorio.png" alt="Inicio de sesión en escritorio" width="960" />

<img src="docs/frontend/capturas/acceso-movil.png" alt="Inicio de sesión en móvil" width="280" />

</details>

<details>
<summary>Salón y mis sesiones</summary>

<img src="docs/frontend/capturas/salon-escritorio.png" alt="Salón y mis sesiones en escritorio" width="960" />

<img src="docs/frontend/capturas/salon-movil.png" alt="Salón y mis sesiones en móvil" width="280" />

</details>

<details>
<summary>Configuración de sesión</summary>

<img src="docs/frontend/capturas/configuracion-escritorio.png" alt="Configuración de sesión en escritorio" width="960" />

<img src="docs/frontend/capturas/configuracion-movil.png" alt="Configuración de sesión en móvil" width="280" />

</details>

<details>
<summary>Sala de espera y código de ingreso</summary>

<img src="docs/frontend/capturas/espera-escritorio.png" alt="Sala de espera y código de ingreso en escritorio" width="960" />

<img src="docs/frontend/capturas/espera-movil.png" alt="Sala de espera y código de ingreso en móvil" width="280" />

</details>

<details>
<summary>Memoria de colores</summary>

<img src="docs/frontend/capturas/memoria-escritorio.png" alt="Memoria de colores en escritorio" width="960" />

<img src="docs/frontend/capturas/memoria-movil.png" alt="Memoria de colores en móvil" width="280" />

</details>

<details>
<summary>4 en Línea</summary>

<img src="docs/frontend/capturas/cuatro-en-linea-escritorio.png" alt="4 en Línea en escritorio" width="960" />

<img src="docs/frontend/capturas/cuatro-en-linea-movil.png" alt="4 en Línea en móvil" width="280" />

</details>

<details>
<summary>Menú de perfil</summary>

<img src="docs/frontend/capturas/perfil-escritorio.png" alt="Menú de perfil en escritorio" width="960" />

<img src="docs/frontend/capturas/perfil-movil.png" alt="Menú de perfil en móvil" width="280" />

</details>

## Desarrollo local

Clona el repositorio y sigue las dos guías. Usa una terminal para cada servicio.

| Servicio | Stack | Guía | URL local |
| --- | --- | --- | --- |
| Frontend | Next.js, TypeScript, Tailwind CSS | [Configurar el frontend](docs/frontend.md) | http://localhost:3000 |
| Backend | Django, Django REST Framework y Supabase | [Configurar el backend](docs/backend.md) | http://localhost:8000 |

Supabase gestiona la autenticación y aloja la base de datos PostgreSQL. Conserva las credenciales locales en los archivos de entorno ignorados por Git.

## Equipo y Scrum

**Daniel R · Jorge U · Santiago C**

[Minutas diarias](docs/scrum/daily_scrum/) · [Planificación de sprints](docs/scrum/sprint_planning/) · [Tablero de Jira](https://puntocomma.atlassian.net/jira/software/projects/SDJ/boards/69)
