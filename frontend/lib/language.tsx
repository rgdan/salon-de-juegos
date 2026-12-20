"use client";

import { NextIntlClientProvider, useTranslations } from "next-intl";
import { useEffect, useSyncExternalStore } from "react";
import es from "@/messages/es.json";
import en from "@/messages/en.json";

type Language = "es" | "en";
let currentLanguage: Language = "es";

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
    // Keep the current language if browser storage is unavailable.
  }
  return currentLanguage;
}

export function setLanguage(language: Language) {
  currentLanguage = language;
  try {
    localStorage.setItem("language", language);
  } catch {
    // Keep the selection for the current page.
  }
  window.dispatchEvent(new Event("app-language-change"));
}

export function LanguageProvider({ children }: { children: React.ReactNode }) {
  const locale = useSyncExternalStore<Language>(subscribe, getLanguage, () => "es");

  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);

  return (
    <NextIntlClientProvider locale={locale} timeZone="UTC" messages={locale === "es" ? es : en}>
      {children}
    </NextIntlClientProvider>
  );
}

export function useErrorMessage() {
  const t = useTranslations("Errors");
  return (code: string) => {
    if (code === "room_full" || code === "stale_revision") return t(code);
    return t("unknown");
  };
}
