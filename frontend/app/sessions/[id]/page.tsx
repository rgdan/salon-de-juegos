import { Suspense } from "react";
import { redirect } from "next/navigation";
import { createClient } from "@/lib/supabase/server";
import { SessionScreen } from "./session-screen";

// Las rutas directas también exigen una sesión válida antes de consultar la partida.
async function SessionRoute({ params }: PageProps<"/sessions/[id]">) {
  const { id } = await params;
  const { data: { user } } = await (await createClient()).auth.getUser();
  if (!user) redirect("/login");
  return <SessionScreen key={id} id={id} />;
}

// El ID dinámico y la autenticación se resuelven dentro de Suspense.
export default function SessionPage(props: PageProps<"/sessions/[id]">) {
  return (
    <Suspense fallback={<main aria-busy="true" />}>
      <SessionRoute {...props} />
    </Suspense>
  );
}
