# Salón de Juegos de Mesa

Un salón web para dos jugadores. Aloja una sesión, comparte tu código y juega varias rondas consecutivas. El marcador se acumula entre rondas y la sesión se puede suspender y retomar más tarde.

| Juego | Objetivo |
| --- | --- |
| **Memoria de colores** | Encuentra pares de colores. |
| **4 en Línea** | Alinea cuatro fichas en horizontal, vertical o diagonal. |

Ambos juegos usan el mismo tablero con motores de reglas independientes. La interfaz está pensada para español e inglés.
## Arquitectura
<img width="1754" height="1240" alt="arquitectura-salon-de-juegos_page-0001" src="https://github.com/user-attachments/assets/42475635-5561-4165-9973-d33b68624d4c" />


## Desarrollo local

Clona el repositorio y sigue las dos guías. Usa una terminal para cada servicio.

| Servicio | Stack | Guía | URL local |
| --- | --- | --- | --- |
| Frontend | Next.js, TypeScript, Tailwind CSS y shadcn/ui | [Configurar el frontend](docs/frontend.md) | http://localhost:3000 |
| Backend | Django, Django REST Framework y Supabase | [Configurar el backend](docs/backend.md) | http://localhost:8000 |

Supabase gestiona la autenticación y aloja la base de datos PostgreSQL. Conserva las credenciales locales en los archivos de entorno ignorados por Git.

## Equipo y Scrum

**Daniel R · Jorge U · Santiago C**

[Minutas diarias](docs/scrum/daily_scrum/) · [Planificación de sprints](docs/scrum/sprint_planning/) · [Tablero de Jira](https://puntocomma.atlassian.net/jira/software/projects/SDJ/boards/69)
