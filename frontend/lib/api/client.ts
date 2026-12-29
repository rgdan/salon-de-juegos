import { createClient } from "@/lib/supabase/client";

// Conserva el código de aplicación y el estado HTTP para decisiones de reintento.
export class ApiError extends Error {
  constructor(public readonly code: string, public readonly status: number) {
    super(code);
  }
}

// Aplica el token de Supabase y la URL base a todas las solicitudes del API.
export async function request<T>(
  path: string,
  body?: object,
  method: "GET" | "POST" | "PATCH" = body ? "POST" : "GET",
  expectedUserId?: string,
): Promise<T> {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL;
  if (!baseUrl) throw new ApiError("api_config", 0);

  const { data } = await createClient().auth.getSession();
  const token = data.session?.access_token;
  // Evita usar el token de otra cuenta si cambia la sesión mientras una consulta está pendiente.
  if (!token || (expectedUserId && data.session?.user.id !== expectedUserId)) {
    throw new ApiError("unauthenticated", 401);
  }

  const headers = new Headers({ Authorization: `Bearer ${token}` });
  if (body) headers.set("Content-Type", "application/json");

  const response = await fetch(`${baseUrl.replace(/\/+$/, "")}/api/v1${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
    cache: "no-store",
  });

  // El servidor entrega códigos estables; la interfaz traduce incluso errores sin cuerpo JSON.
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new ApiError(typeof error?.code === "string" ? error.code : "unknown", response.status);
  }

  return response.json() as Promise<T>;
}
