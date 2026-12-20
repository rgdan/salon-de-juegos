"use client";

import { useLocale, useTranslations } from "next-intl";
import { useState } from "react";
import { setGuestLanguage } from "@/lib/language";
import { usePlayerProfile } from "@/lib/player-profile";
import { Button } from "@/components/ui/button";

export function LanguageSelector() {
  const locale = useLocale();
  const t = useTranslations("Common");
  const { userId, profile, saving, save, error, retry } = usePlayerProfile();
  const [failedFor, setFailedFor] = useState<string>();

  async function changeLanguage(language: "es" | "en") {
    if (userId === null) return setGuestLanguage(language);
    if (!userId || !profile || saving || language === profile.language) return;
    setFailedFor(undefined);
    try {
      const confirmed = await save({ language });
      if (confirmed.language !== language) setFailedFor(userId);
    } catch {
      setFailedFor(userId);
    }
  }

  return (
    <div className="flex flex-wrap items-center justify-end gap-2 text-sm">
      {userId && failedFor === userId && (
        <span role="alert" className="text-destructive">{t("languageError")}</span>
      )}
      {error && !profile && (
        <Button variant="outline" size="sm" onClick={() => retry()}>{t("retryLanguage")}</Button>
      )}
      <label className="flex items-center gap-2">
        <span>{t("language")}</span>
        <select
          value={locale}
          disabled={saving || (userId !== null && !profile)}
          onChange={(event) => changeLanguage(event.target.value === "en" ? "en" : "es")}
          className="rounded-md border bg-background px-3 py-2"
        >
          <option value="es">Español</option>
          <option value="en">English</option>
        </select>
      </label>
    </div>
  );
}
