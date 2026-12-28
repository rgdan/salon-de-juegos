"use client";

import { NextIntlClientProvider, useTranslations } from "next-intl";
import { useEffect, useSyncExternalStore } from "react";
import { usePlayerProfile } from "@/lib/player-profile";
import es from "@/messages/es.json";
import en from "@/messages/en.json";

type Language = "es" | "en";
let currentLanguage: Language = "es";

// React se suscribe a cambios del idioma tanto en esta pestaña como en las demás.
function subscribe(callback: () => void) {
  window.addEventListener("storage", callback);
  window.addEventListener("app-language-change", callback);
  return () => {
    window.removeEventListener("storage", callback);
    window.removeEventListener("app-language-change", callback);
  };
}

function getLanguage(): Language {
  try {
    const saved = localStorage.getItem("language");
    if (saved === "es" || saved === "en") currentLanguage = saved;
  } catch {
    // Si el navegador bloquea localStorage, se conserva el idioma en memoria.
  }
  return currentLanguage;
}

export function setGuestLanguage(language: Language) {
  currentLanguage = language;
  try {
    localStorage.setItem("language", language);
  } catch {
    // La selección sigue disponible aunque no pueda persistirse.
  }
  // El evento storage solo se emite en otras pestañas.
  window.dispatchEvent(new Event("app-language-change"));
}

// Une las preferencias del navegador y del perfil en una única fuente de traducciones.
export function LanguageProvider({ children }: { children: React.ReactNode }) {
  const { userId, profile } = usePlayerProfile();
  const guestLanguage = useSyncExternalStore<Language>(subscribe, getLanguage, () => "es");
  // Una cuenta autenticada usa su perfil como fuente del idioma.
  const locale = userId === null ? guestLanguage : profile?.language ?? "es";

  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);

  return (
    <NextIntlClientProvider locale={locale} timeZone="UTC" messages={locale === "es" ? es : en}>
      {children}
    </NextIntlClientProvider>
  );
}

// Los códigos del API tienen traducción estable y un mensaje de respaldo.
export function useErrorMessage() {
  const t = useTranslations("Errors");
  return (code: string) => {
    return t(t.has(code) ? code : "unknown");
  };
}
