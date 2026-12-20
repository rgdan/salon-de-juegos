import { createServerClient, type CookieOptions } from "@supabase/ssr";
import { NextResponse, type NextRequest } from "next/server";

export async function updateSession(request: NextRequest) {
  const cookies: { name: string; value: string; options: CookieOptions }[] = [];
  const headers = new Headers();
  const supabase = createServerClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY!,
    {
      cookies: {
        getAll: () => request.cookies.getAll(),
        setAll(updates, cacheHeaders) {
          for (const { name, value } of updates) {
            request.cookies.set(name, value);
          }
          cookies.push(...updates);
          for (const [name, value] of Object.entries(cacheHeaders)) {
            headers.set(name, value);
          }
        },
      },
    },
  );

  await supabase.auth.getClaims();

  // El servidor recibe la solicitud actualizada y el navegador guarda las cookies.
  const response = NextResponse.next({ request, headers });
  for (const { name, value, options } of cookies) {
    response.cookies.set(name, value, options);
  }
  return response;
}
