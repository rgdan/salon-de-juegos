# Frontend

[← Volver al proyecto](../README.md)

La interfaz vive en `frontend/` y usa Next.js con App Router, TypeScript, Tailwind CSS y shadcn/ui.

## Configuración local

Usa Node.js 24 LTS y npm. Desde la raíz del repositorio, instala las versiones del archivo de bloqueo y copia las variables de ejemplo.

```bash
cd frontend
npm ci
cp .env.example .env.local
```

| Variable | Valor local |
| --- | --- |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` para el backend local. |
| `NEXT_PUBLIC_SUPABASE_URL` | URL del proyecto Supabase del equipo. |
| `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` | Clave publicable de ese proyecto, con prefijo `sb_publishable_`. |

Usa solo valores públicos en las variables con prefijo `NEXT_PUBLIC_`. Guarda el archivo como `frontend/.env.local`.

```bash
npm run dev
```

Abre `http://localhost:3000`. Para verificar el API desde el navegador, levanta también el backend con su [guía de configuración](backend.md). La página inicial se edita en `frontend/app/page.tsx` y los componentes de shadcn/ui viven en `frontend/components/ui/`.

```bash
npm run lint
npm run build
```

## Despliegue

En Vercel, usa `frontend/` como **Root Directory** y agrega las variables públicas del entorno. Configura `NEXT_PUBLIC_API_URL` con la URL pública de Django y comparte con quien despliega el API el origen del sitio para que lo permita en CORS.
