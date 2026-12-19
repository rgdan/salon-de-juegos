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

Los ejemplos JSON de ambos juegos están en [`docs/api/examples/`](api/examples/) y sirven como datos de prueba desde Next.js. Cada ejemplo se valida contra el esquema en las pruebas, así que no se desfasan. Toda falla responde `{"code": "...", "detail": "..."}` y la interfaz traduce por `code`.

Las vistas solo enrutan y transforman HTTP. Las decisiones de aplicación y de juego pasan por los servicios de `backend/api/services.py`, que se eligen con `API_PROFILE_SERVICE` y `API_SESSION_SERVICE` en `settings.py`. Mientras una historia no conecte el suyo, la ruta responde `501 not_implemented`. [Qué se hizo, cómo y por qué](api/quesehizoycomo.txt)

### Pruebas del contrato

No necesitan base de datos.

```bash
python -m pip install -r requirements-dev.txt
python manage.py test api
```

## Despliegue

En Vercel, usa `backend/` como **Root Directory**. Configura la clave Django y la URI de Postgres en las variables privadas del proyecto, establece `DEBUG=False` y agrega el hostname del API a `ALLOWED_HOSTS`. En `CORS_ALLOWED_ORIGINS`, agrega el origen HTTPS del frontend sin barra final. Para Vercel Functions usa el **Transaction pooler**, desactiva los prepared statements en el driver y los cursores de servidor en Django en esa conexión. Para aplicar migraciones desde tu terminal, usa la conexión del entorno correspondiente en modo sesión. [Conexiones a Supabase](https://supabase.com/docs/guides/database/connecting-to-postgres) · [Django con un pool transaccional](https://docs.djangoproject.com/en/5.2/ref/databases/#transaction-pooling-and-server-side-cursors)
