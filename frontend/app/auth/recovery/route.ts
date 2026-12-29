import { NextResponse, type NextRequest } from "next/server";
import { createClient } from "@/lib/supabase/server";

// Canjea el enlace de recuperación por una sesión válida antes de mostrar el formulario.
export async function GET(request: NextRequest) {
  const params = request.nextUrl.searchParams;
  const code = params.get("code");
  const tokenHash = params.get("token_hash");
  const destination = new URL("/reset-password", request.url);

  try {
    const { auth } = await createClient();
    // El enlace PKCE estándar usa el código; la plantilla con hash también funciona en otro dispositivo.
    const result = tokenHash && params.get("type") === "recovery"
      ? await auth.verifyOtp({ token_hash: tokenHash, type: "recovery" })
      : code ? await auth.exchangeCodeForSession(code) : null;
    if (!result?.data.session || result.error) destination.searchParams.set("invalid", "1");
  } catch {
    destination.searchParams.set("invalid", "1");
  }

  // La URL final no conserva el token de un solo uso.
  return NextResponse.redirect(destination, { headers: { "Cache-Control": "no-store", "Referrer-Policy": "no-referrer" } });
}
