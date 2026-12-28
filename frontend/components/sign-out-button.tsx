"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { createClient } from "@/lib/supabase/client";

export function SignOutButton() {
  const t = useTranslations("Auth");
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
    <div className="space-y-2">
      <Button type="button" variant="outline" className="w-full" disabled={loading} onClick={signOut}>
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
