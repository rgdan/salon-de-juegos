import type { NextRequest } from "next/server";
import { updateSession } from "@/lib/supabase/proxy";

// El proxy de Next.js mantiene la sesión antes de entregar la solicitud a las páginas.
export function proxy(request: NextRequest) {
  return updateSession(request);
}

// Los recursos estáticos no necesitan renovar la sesión de Supabase.
export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico|.*\\.(?:svg|png|jpg|jpeg|gif|webp)$).*)"],
};
