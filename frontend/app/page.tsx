import { Suspense } from "react";
import { redirect } from "next/navigation";
import { SignOutButton } from "@/components/sign-out-button";
import { Button } from "@/components/ui/button";
import { createClient } from "@/lib/supabase/server";

async function GameRoom() {
  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) redirect("/login");

  return (
    <main className="mx-auto max-w-xl space-y-4 p-8">
      <h1 className="text-3xl font-bold">Salón de Juegos</h1>
      <Button disabled>Alojar partida</Button>
      <SignOutButton />
    </main>
  );
}

export default function Home() {
  return (
    <Suspense fallback={<div aria-busy="true" className="mx-auto mt-8 h-24 w-64 animate-pulse rounded-xl bg-muted" />}>
      <GameRoom />
    </Suspense>
  );
}
