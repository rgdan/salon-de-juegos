# Backend

[Proyecto](../README.md) · [Frontend](frontend.md)

## Arranque local

Usa Python 3.12 o 3.13. Desde la raíz:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp -n .env.example .env
```

Genera `SECRET_KEY` con `python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'`. Configura `DATABASE_URL` con la URI privada del **Session pooler** de Supabase (puerto 5432, `sslmode=require`) y `SUPABASE_URL` con la URL del proyecto, sin `/auth/v1`. Para desarrollo, la plantilla ya permite el frontend en `http://localhost:3000`.

```bash
python manage.py check
python manage.py migrate
python manage.py runserver
```

Con el servidor levantado, `curl -fsS http://localhost:8000/api/v1/health/` devuelve `{"status":"ok"}`. Para probar el flujo completo, abre el frontend y usa dos cuentas del mismo proyecto Supabase.

## Desarrollo

[Componentes y archivos](backend/componentes.md) · [Flujo y almacenamiento](backend/flujo.md) · [API y motores](backend/api.md)

## Despliegue

Usa `DEBUG=False`, configura el hostname del API en `ALLOWED_HOSTS` y el origen HTTPS del frontend en `CORS_ALLOWED_ORIGINS`. Aplica migraciones con una conexión en modo sesión.
