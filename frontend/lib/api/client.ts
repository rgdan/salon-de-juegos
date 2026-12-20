import { createClient } from "@/lib/supabase/client";

export class ApiError extends Error {
  constructor(public readonly code: string, public readonly status: number) {
    super(code);
  }
}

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

  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new ApiError(typeof error?.code === "string" ? error.code : "unknown", response.status);
  }

  return response.json() as Promise<T>;
}
