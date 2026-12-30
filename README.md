# Salón de Juegos de Mesa

Proyecto de Diseño de Software

Un salón web para dos jugadores. Crea una sesión, comparte el código de ingreso y juega varias rondas con un marcador acumulado. Puedes suspender la sesión y retomarla más tarde.

[Interfaz](#interfaz) · [Desarrollo local](#desarrollo-local) · [Documentación](#documentación) · [Equipo y Scrum](#equipo-y-scrum)

## Juegos

| Juego | Objetivo |
| --- | --- |
| **Memoria de colores** | Encuentra pares de colores. |
| **Conecta N** | Alinea la cantidad elegida de fichas en horizontal, vertical o diagonal. |

El perfil guarda el nick, idioma, puntos y nivel. El salón está disponible en español e inglés.

## Interfaz

Abre cada pantalla para ver su versión de escritorio y móvil. Las pantallas de jugadores autenticados usan datos de ejemplo.

<details>
<summary>Inicio de sesión</summary>

<img src="docs/frontend/capturas/acceso-escritorio.png" alt="Inicio de sesión en escritorio" width="720" />
<img src="docs/frontend/capturas/acceso-movil.png" alt="Inicio de sesión en móvil" width="210" />

</details>

<details>
<summary>Salón y mis sesiones</summary>

<img src="docs/frontend/capturas/salon-escritorio.png" alt="Salón y mis sesiones en escritorio" width="720" />
<img src="docs/frontend/capturas/salon-movil.png" alt="Salón y mis sesiones en móvil" width="210" />

</details>

<details>
<summary>Configuración de sesión</summary>

<img src="docs/frontend/capturas/configuracion-escritorio.png" alt="Configuración de sesión en escritorio" width="720" />
<img src="docs/frontend/capturas/configuracion-movil.png" alt="Configuración de sesión en móvil" width="210" />

</details>

<details>
<summary>Sala de espera y código de ingreso</summary>

<img src="docs/frontend/capturas/espera-escritorio.png" alt="Sala de espera y código de ingreso en escritorio" width="720" />
<img src="docs/frontend/capturas/espera-movil.png" alt="Sala de espera y código de ingreso en móvil" width="210" />

</details>

<details>
<summary>Memoria de colores</summary>

<img src="docs/frontend/capturas/memoria-escritorio.png" alt="Memoria de colores en escritorio" width="720" />
<img src="docs/frontend/capturas/memoria-movil.png" alt="Memoria de colores en móvil" width="210" />

</details>

<details>
<summary>4 en Línea</summary>

<img src="docs/frontend/capturas/cuatro-en-linea-escritorio.png" alt="4 en Línea en escritorio" width="720" />
<img src="docs/frontend/capturas/cuatro-en-linea-movil.png" alt="4 en Línea en móvil" width="210" />

</details>

<details>
<summary>Menú de perfil</summary>

<img src="docs/frontend/capturas/perfil-escritorio.png" alt="Menú de perfil en escritorio" width="720" />
<img src="docs/frontend/capturas/perfil-movil.png" alt="Menú de perfil en móvil" width="210" />

</details>

## Desarrollo local

Clona el repositorio y abre una terminal para cada servicio. Ambos deben usar el mismo proyecto de Supabase.

| Servicio | Tecnologías | Arranque |
| --- | --- | --- |
| Frontend | Next.js · TypeScript · Tailwind CSS | [Guía](docs/frontend.md) · http://localhost:3000 |
| Backend | Django · Django REST Framework · PostgreSQL | [Guía](docs/backend.md) · http://localhost:8000 |

Supabase gestiona la autenticación y la base de datos. Guarda las credenciales en los archivos de entorno locales ignorados por Git.

## Documentación

| Frontend | Backend |
| --- | --- |
| [Componentes](docs/frontend/componentes.md) | [Componentes](docs/backend/componentes.md) |
| [Flujo de datos](docs/frontend/flujo.md) | [Flujo y almacenamiento](docs/backend/flujo.md) |
| | [API y motores](docs/backend/api.md) |

[Contrato OpenAPI](docs/api/openapi.yaml) · [Ejemplos JSON](docs/api/examples/)

## Equipo y Scrum

**Daniel R · Jorge U · Santiago C**

[Minutas diarias](docs/scrum/daily_scrum/) · [Planificación de sprints](docs/scrum/sprint_planning/) · [Tablero de Jira](https://puntocomma.atlassian.net/jira/software/projects/SDJ/boards/69)
