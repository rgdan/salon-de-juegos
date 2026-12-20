"use client";

import { useLocale, useTranslations } from "next-intl";
import { setLanguage } from "@/lib/language";

export function LanguageSelector() {
  const locale = useLocale();
  const t = useTranslations("Common");

  return (
    <label className="flex items-center gap-2 text-sm">
      <span>{t("language")}</span>
      <select
        value={locale}
        onChange={(event) => setLanguage(event.target.value === "en" ? "en" : "es")}
        className="rounded-md border bg-background px-3 py-2"
      >
        <option value="es">Español</option>
        <option value="en">English</option>
      </select>
    </label>
  );
}
