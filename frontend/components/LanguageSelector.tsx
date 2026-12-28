"use client";

import { useLocale } from "next-intl";
import { setGuestLanguage } from "@/lib/language";

export function LanguageSelector() {
  const locale = useLocale();
  const target = locale === "es" ? "en" : "es";
  return (
    <button type="button" className="min-h-11 px-2 text-sm font-semibold" onClick={() => setGuestLanguage(target)}>
      {target === "en" ? "English" : "Español"}
    </button>
  );
}
