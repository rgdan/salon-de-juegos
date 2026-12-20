"use client";

import type { ReactNode } from "react";
import { useTranslations } from "next-intl";
import { Button } from "@/components/ui/button";
import { PlayerProfile } from "@/components/player-profile";

export function GameRoom({ children }: { children: ReactNode }) {
  const t = useTranslations("Common");

  return (
    <main className="mx-auto max-w-xl space-y-4 p-8">
      <h1 className="text-3xl font-bold">{t("title")}</h1>
      <PlayerProfile />
      <Button disabled>{t("host")}</Button>
      {children}
    </main>
  );
}
