"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { createClient } from "@/lib/supabase/client";

export function SignOutButton() {
  const [status, setStatus] = useState<"idle" | "loading" | "error">("idle");
  const loading = status === "loading";

  async function signOut() {
    if (loading) return;
    setStatus("loading");
    try {
      const { error } = await createClient().auth.signOut({ scope: "local" });
      if (error) throw error;
      window.location.replace("/login");
    } catch {
      setStatus("error");
    }
  }

  return (
    <div lang="es" className="space-y-2">
      <Button type="button" variant="outline" disabled={loading} onClick={signOut}>
        {loading ? "Cerrando sesión…" : "Cerrar sesión"}
      </Button>
      {status === "error" && (
        <p role="alert" className="text-sm text-destructive">
          No pudimos cerrar la sesión. Vuelve a intentarlo.
        </p>
      )}
    </div>
  );
}
