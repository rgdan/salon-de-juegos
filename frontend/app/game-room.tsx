"use client";

import { useState, type ReactNode } from "react";
import { useTranslations } from "next-intl";
import { Button } from "@/components/ui/button";
import { PlayerProfile } from "@/components/player-profile";
import { SessionList } from "@/components/sessions/session-list";
import { usePlayerProfile } from "@/lib/player-profile";
import { CreateSessionForm } from "@/components/sessions/create-session-form";
import { JoinSessionForm } from "@/components/sessions/join-session-form";
import { useSessionAdmission } from "@/components/sessions/use-session-admission";

export function GameRoom({ children }: { children: ReactNode }) {
  const { userId } = usePlayerProfile();
  const t = useTranslations("Session");
  if (userId === undefined) return <main role="status">{t("loadingList")}</main>;
  if (!userId) return <main><a className="underline" href="/login">{t("signIn")}</a></main>;
  return <PlayerRoom key={userId} userId={userId}>{children}</PlayerRoom>;
}

function PlayerRoom({ userId, children }: { userId: string; children: ReactNode }) {
  const t = useTranslations("Common");
  const [hosting, setHosting] = useState(false);
  const admission = useSessionAdmission(() => setHosting(false));

  function toggleHosting() {
    admission.clearError();
    setHosting(!hosting);
  }

  return (
    <main className="mx-auto w-full max-w-xl space-y-4 p-4 sm:p-8">
      <h1 className="text-3xl font-bold">{t("title")}</h1>
      <PlayerProfile />
      {hosting ? (
        <CreateSessionForm admission={admission} onCancel={toggleHosting} />
      ) : (
        <section className="space-y-4 rounded-xl border bg-card p-5 shadow-sm">
          <Button type="button" className="h-10 w-full" disabled={admission.sending} onClick={toggleHosting}>
            {t("host")}
          </Button>
          <JoinSessionForm admission={admission} />
        </section>
      )}
      <SessionList userId={userId} />
      {children}
    </main>
  );
}
