import { Suspense } from "react";
import { redirect } from "next/navigation";
import { createClient } from "@/lib/supabase/server";
import { AuthForm } from "./auth-form";

export const metadata = { title: "Salón de Juegos" };

async function LoginSession() {
  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (user) redirect("/");

  return <AuthForm />;
}

export default function LoginPage() {
  return (
    <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center gap-6 p-6">
      <h1 lang="es" className="text-3xl font-bold">Salón de Juegos</h1>
      <Suspense fallback={<div aria-busy="true" className="h-96 animate-pulse rounded-xl bg-muted" />}>
        <LoginSession />
      </Suspense>
    </main>
  );
}
