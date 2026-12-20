import { Suspense } from "react";
import { redirect } from "next/navigation";
import { SignOutButton } from "@/components/sign-out-button";
import { createClient } from "@/lib/supabase/server";
import { GameRoom } from "./game-room";

async function ProtectedGameRoom() {
  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) redirect("/login");

  return (
    <GameRoom>
      <SignOutButton />
    </GameRoom>
  );
}

export default function Home() {
  return (
    <Suspense fallback={<div aria-busy="true" className="mx-auto mt-8 h-24 w-64 animate-pulse rounded-xl bg-muted" />}>
      <ProtectedGameRoom />
    </Suspense>
  );
}
