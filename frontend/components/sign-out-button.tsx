"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { createClient } from "@/lib/supabase/client";

// La salida se confirma con Supabase antes de cambiar a la pantalla de acceso.
export function SignOutButton() {
  const t = useTranslations("Auth");
  const [status, setStatus] = useState<"idle" | "loading" | "error">("idle");
  // El estado de salida bloquea clics repetidos y permite reintentar tras un error.
  const loading = status === "loading";

  async function signOut() {
    if (loading) return;
    setStatus("loading");
    try {
      // Cierra esta sesión del navegador sin desconectar los demás dispositivos.
      const { error } = await createClient().auth.signOut({ scope: "local" });
      if (error) throw error;
      // La navegación reemplaza la pantalla protegida después de borrar la sesión local.
      window.location.replace("/login");
    } catch {
      setStatus("error");
    }
  }

  return (
    <div className="space-y-2">
      <Button type="button" variant="outline" className="w-full" disabled={loading} onClick={/* La salida ocurre solo cuando se pulsa este control. */ signOut}>
        {loading ? t("signingOut") : t("signOut")}
      </Button>
      {status === "error" && (
        <p role="alert" className="text-sm text-destructive">
          {t("signOutError")}
        </p>
      )}
    </div>
  );
}
