"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { ArrowUpRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { GameArt } from "@/components/game-art";
import { SessionList } from "@/components/sessions/session-list";
import { usePlayerProfile } from "@/lib/player-profile";
import { CreateSessionForm } from "@/components/sessions/create-session-form";
import { JoinSessionForm } from "@/components/sessions/join-session-form";
import { useSessionAdmission } from "@/components/sessions/use-session-admission";

// Espera la identidad antes de montar los formularios y la lista de sesiones de esa cuenta.
export function GameRoom() {
  const { userId } = usePlayerProfile();
  const t = useTranslations("Session");
  if (userId === undefined) return <main className="app-container" role="status">{t("loadingList")}</main>;
  if (!userId) return <main className="app-container"><a className="underline" href="/login">{t("signIn")}</a></main>;
  // Cambiar de cuenta reinicia también el formulario de ingreso y su estado.
  return <PlayerRoom key={userId} userId={userId} />;
}

// El alojamiento y el ingreso comparten el estado de envío para evitar operaciones simultáneas.
function PlayerRoom({ userId }: { userId: string }) {
  const t = useTranslations("Lobby");
  const [hosting, setHosting] = useState(false);
  const admission = useSessionAdmission(() => setHosting(false));

  function toggleHosting() {
    // Al alternar entre ingreso y alojamiento, los avisos del formulario anterior ya no aplican.
    admission.clearError();
    setHosting(!hosting);
  }

  // Al configurar una sesión se sustituye el contenido del salón por el plan de rondas.
  if (hosting) return (
    <main className="app-container flex-1">
      <CreateSessionForm admission={admission} onCancel={toggleHosting} />
    </main>
  );

  return (
    <main className="flex-1">
      <section className="flex min-h-45 items-center justify-between gap-4 overflow-hidden bg-primary px-[4%] py-8 text-white md:min-h-62 md:px-[5%]">
        <div className="min-w-0">
          <p className="mb-3 text-[11px] font-bold tracking-widest">{t("playerModes").toUpperCase()}</p>
          <h1 className="page-title uppercase">{t("headline")}</h1>
          <p className="mt-3 text-sm sm:text-base">{t("intro")}</p>
        </div>
        <GameArt className="max-w-[100px] sm:max-w-[230px] lg:max-w-[255px]" />
      </section>
      <div className="app-container grid gap-8 md:grid-cols-2">
        <div className="grid content-start gap-4">
          <section className="grid gap-4 border border-foreground bg-memory p-5 sm:p-6">
            <h2 className="section-title">{t("hostTitle")}</h2>
            <p className="text-muted-foreground">{t("hostIntro")}</p>
            <Button className="min-h-11 w-full" disabled={admission.sending} onClick={/* Abre el formulario de alojamiento sin crear aún una sesión. */ toggleHosting}>
              {t("title")} <ArrowUpRight aria-hidden="true" />
            </Button>
          </section>
          <section className="grid gap-4 border border-foreground bg-connect p-5 sm:p-6">
            <h2 className="section-title">{t("joinTitle")}</h2>
            <JoinSessionForm admission={admission} />
          </section>
        </div>
        <SessionList userId={userId} />
      </div>
    </main>
  );
}
