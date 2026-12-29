import { Suspense } from "react";
import { createClient } from "@/lib/supabase/server";
import { ResetPasswordForm } from "./reset-password-form";

// El formulario requiere una sesión autenticada obtenida al abrir el enlace de recuperación.
async function RecoverySession({ searchParams }: PageProps<"/reset-password">) {
  const { invalid } = await searchParams;
  const { auth } = await createClient();
  const { data: { user } } = await auth.getUser();
  return <ResetPasswordForm valid={Boolean(user) && invalid !== "1"} email={user?.email ?? ""} />;
}

export default function ResetPasswordPage(props: PageProps<"/reset-password">) {
  return (
    <main className="flex flex-1 flex-col">
      <Suspense fallback={<div aria-busy="true" className="min-h-[70vh] animate-pulse bg-muted" />}>
        <RecoverySession {...props} />
      </Suspense>
    </main>
  );
}
