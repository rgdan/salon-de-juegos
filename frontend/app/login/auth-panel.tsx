"use client";

import { useTranslations } from "next-intl";
import type { ReactNode } from "react";
import { GameArt } from "@/components/game-art";

// Comparte el cartel y el espacio del formulario entre las pantallas de acceso.
export function AuthPanel({ children }: { children: ReactNode }) {
  const t = useTranslations("Auth");
  return (
    <div className="grid flex-1 md:grid-cols-[1.1fr_.9fr]">
      <section className="flex min-h-70 flex-col justify-between gap-5 overflow-hidden bg-primary p-[5%] text-white md:min-h-[75vh] md:p-[9%]">
        <p className="text-xs font-bold tracking-widest">SALÓN DE JUEGOS</p>
        <h1 className="max-w-[10ch] text-[clamp(2.8rem,8vw,8rem)] font-black uppercase leading-[.94] tracking-[-.07em]">{t("poster")}</h1>
        <GameArt className="ml-auto max-w-[135px] md:max-w-[380px]" />
        <p className="text-xs font-bold tracking-wide">{t("games")}</p>
      </section>
      <section className="grid place-items-center px-[5%] py-10 md:px-[8%]">
        <div className="grid w-full max-w-[410px] gap-5">
          {children}
        </div>
      </section>
    </div>
  );
}
