# Frontend

[Proyecto](../README.md) · [Backend](backend.md)

Interfaz web con Next.js, TypeScript y Tailwind CSS.

## Arranque local

### 1. Instalar dependencias

Usa Node.js 24 y npm. Desde la raíz:

```bash
cd frontend
npm ci
cp -n .env.example .env.local
```

### 2. Configurar el entorno

| Variable en `.env.local` | Valor |
| --- | --- |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000`, sin `/api/v1`. |
| `NEXT_PUBLIC_SUPABASE_URL` | URL del mismo proyecto Supabase que usa Django. |
| `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` | Clave publicable del proyecto. |

### 3. Iniciar el servidor

```bash
npm run dev
```

Abre <http://localhost:3000> con el backend en otra terminal.

## Verificación

```bash
npm run lint
npm run build
```

## Desarrollo

- [Componentes y archivos](frontend/componentes.md)
- [Flujo de datos](frontend/flujo.md)

## Despliegue

Para desplegar en Vercel, usa `frontend/` como raíz, configura las mismas tres variables y apunta `NEXT_PUBLIC_API_URL` al backend desplegado. Su configuración de CORS debe permitir el origen del frontend.
