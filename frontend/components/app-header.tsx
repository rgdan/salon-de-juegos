"use client";

import Link from "next/link";
import { usePlayerProfile } from "@/lib/player-profile";
import { LanguageSelector } from "./LanguageSelector";
import { PlayerProfile } from "./player-profile";

// La cabecera cambia el control de idioma por el menú de perfil al autenticar.
export function AppHeader() {
  const { userId } = usePlayerProfile();
  return (
    <header className="flex min-h-[76px] items-center justify-between gap-4 border-b border-foreground px-[4%] md:px-[5%]">
      <Link href="/" aria-label="Salón de Juegos" className="flex items-center gap-3 py-3 font-black text-xs leading-none tracking-tight">
        <span className="flex -rotate-12 gap-1" aria-hidden="true">
          <span className="size-3.5 rounded-full bg-primary shadow-[0_2px_#142e72]"/>
          <span className="mt-1 size-3.5 rounded-full bg-destructive shadow-[0_2px_#7d2028]"/>
        </span>
        <span>SALÓN DE<br/>JUEGOS</span>
      </Link>
      {/* Durante la comprobación inicial no se muestran acciones específicas de una cuenta. */}
      {userId ? <PlayerProfile key={userId} /> : userId === null ? <LanguageSelector /> : null}
    </header>
  );
}
