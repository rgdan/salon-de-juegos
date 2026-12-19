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

## Despliegue

En Vercel, usa `backend/` como **Root Directory**. Configura la clave Django y la URI de Postgres en las variables privadas del proyecto, establece `DEBUG=False` y agrega el hostname del API a `ALLOWED_HOSTS`. En `CORS_ALLOWED_ORIGINS`, agrega el origen HTTPS del frontend sin barra final. Para Vercel Functions usa el **Transaction pooler**, desactiva los prepared statements en el driver y los cursores de servidor en Django en esa conexión. Para aplicar migraciones desde tu terminal, usa la conexión del entorno correspondiente en modo sesión. [Conexiones a Supabase](https://supabase.com/docs/guides/database/connecting-to-postgres) · [Django con un pool transaccional](https://docs.djangoproject.com/en/5.2/ref/databases/#transaction-pooling-and-server-side-cursors)
