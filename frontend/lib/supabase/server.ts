import { createServerClient } from "@supabase/ssr";
import { cookies } from "next/headers";
import { connection } from "next/server";

// Las vistas de servidor reciben las credenciales de las cookies de la solicitud actual.
export async function createClient() {
    // La expiración del token debe consultarse en cada solicitud, fuera del prerenderizado.
    await connection();
    const cookieStore = await cookies();

    return createServerClient(
        process.env.NEXT_PUBLIC_SUPABASE_URL!,
        process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY!,
        {
            cookies: {
                getAll() {
                    return cookieStore.getAll();
                },
                setAll(cookiesToSet) {
                    try {
                        cookiesToSet.forEach(({ name, value, options }) =>
                            cookieStore.set(name, value, options)
                        );
                    } catch {
                        // Los Server Components no pueden escribir cookies; el proxy las renueva.
                    }
                }
            }
        }
    );
}
