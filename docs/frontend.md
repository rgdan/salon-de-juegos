# Frontend

[Proyecto](../README.md) · [Backend](backend.md)

## Arranque local

Usa Node.js 24 y npm. Desde la raíz:

```bash
cd frontend
npm ci
cp -n .env.example .env.local
```

| Variable en `.env.local` | Valor |
| --- | --- |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000`, sin `/api/v1`. |
| `NEXT_PUBLIC_SUPABASE_URL` | URL del mismo proyecto Supabase que usa Django. |
| `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` | Clave publicable del proyecto. |

```bash
npm run dev
```

Abre <http://localhost:3000> con el backend en otra terminal. Para comprobar cambios, ejecuta `npm run lint` y `npm run build`.

## Desarrollo

[Componentes y archivos](frontend/componentes.md) · [Flujo de datos](frontend/flujo.md)

## Despliegue

Para desplegar en Vercel, usa `frontend/` como raíz, configura las mismas tres variables y apunta `NEXT_PUBLIC_API_URL` al backend desplegado. Su configuración de CORS debe permitir el origen del frontend.
