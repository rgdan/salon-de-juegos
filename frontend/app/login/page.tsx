import { Suspense } from "react";
import { redirect } from "next/navigation";
import { createClient } from "@/lib/supabase/server";
import { AuthForm } from "./auth-form";

export const metadata = { title: "Salón de Juegos" };

// Una cuenta con sesión vigente vuelve directamente al salón.
async function LoginSession() {
  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (user) redirect("/");

  return <AuthForm />;
}

// La pantalla de acceso comparte la estructura general mientras se comprueba la sesión.
export default function LoginPage() {
  return (
    <main className="flex flex-1 flex-col">
      <Suspense fallback={<div aria-busy="true" className="min-h-[70vh] animate-pulse bg-muted" />}>
        <LoginSession />
      </Suspense>
    </main>
  );
}
