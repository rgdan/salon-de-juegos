# Backend

[Proyecto](../README.md) · [Frontend](frontend.md)

API REST con Django, Django REST Framework y PostgreSQL en Supabase.

## Arranque local

### 1. Instalar dependencias

Usa Python 3.12 o 3.13. Desde la raíz:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp -n .env.example .env
```

### 2. Configurar el entorno

Genera una clave secreta para Django.

```bash
python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'
```

| Variable en `.env` | Valor |
| --- | --- |
| `SECRET_KEY` | Clave generada en el paso anterior. |
| `DATABASE_URL` | URI privada del **Session pooler** de Supabase (puerto 5432, `sslmode=require`). |
| `SUPABASE_URL` | URL del proyecto, sin `/auth/v1`. |

La plantilla configura los valores locales de `DEBUG`, `ALLOWED_HOSTS` y `CORS_ALLOWED_ORIGINS`.

### 3. Iniciar el servidor

```bash
python manage.py check
python manage.py migrate
python manage.py runserver
```

## Verificación

```bash
curl -fsS http://localhost:8000/api/v1/health/
```

La respuesta esperada es `{"status":"ok"}`. Para probar el flujo completo, abre el frontend y usa dos cuentas del mismo proyecto Supabase.

## Desarrollo

- [Componentes y archivos](backend/componentes.md)
- [Flujo y almacenamiento](backend/flujo.md)
- [API y motores](backend/api.md)

## Despliegue

Usa `DEBUG=False`, configura el hostname del API en `ALLOWED_HOSTS` y el origen HTTPS del frontend en `CORS_ALLOWED_ORIGINS`. Aplica migraciones con una conexión en modo sesión.
