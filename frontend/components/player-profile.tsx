"use client";

import { ChevronDown, CircleUserRound, X } from "lucide-react";
import { useTranslations } from "next-intl";
import { useId, useState, type SubmitEvent } from "react";
import { Button } from "@/components/ui/button";
import { SignOutButton } from "@/components/sign-out-button";
import type { PlayerProfile as Profile } from "@/lib/api/profile";
import { usePlayerProfile } from "@/lib/player-profile";

export function PlayerProfile() {
  const t = useTranslations("Profile");
  const { userId, profile, error, retry, isValidating } = usePlayerProfile();
  const menuId = useId();
  const name = profile?.nick || t("title");

  return (
    <>
      <button
        type="button"
        popoverTarget={menuId}
        className="flex min-h-11 max-w-60 items-center gap-2 text-sm font-bold"
        aria-label={`${name} · ${t("title")}`}
      >
        <CircleUserRound className="size-8 shrink-0 stroke-1" aria-hidden="true" />
        <span className="truncate">{name}</span>
        <ChevronDown className="size-4 shrink-0" aria-hidden="true" />
      </button>
      <div
        id={menuId}
        popover="auto"
        role="dialog"
        aria-label={t("title")}
        className="fixed inset-auto top-17 right-[4%] m-0 max-h-[calc(100dvh-5rem)] w-[min(350px,calc(100%_-_2rem))] overflow-auto rounded-lg border border-foreground bg-background p-5 text-foreground shadow-xl md:right-[5%]"
      >
        <div className="mb-4 flex items-center justify-between gap-3">
          <h2 className="text-xl font-bold tracking-tight">{t("title")}</h2>
          <Button variant="outline" size="icon" popoverTarget={menuId} popoverTargetAction="hide" aria-label={t("close")}><X /></Button>
        </div>
        {profile ? <ProfileEditor key={userId} profile={profile} /> : error ? (
          <div className="space-y-3">
            <p role="alert" className="text-sm text-destructive">{t("loadError")}</p>
            <Button variant="outline" disabled={isValidating} onClick={() => void retry()}>{t("retry")}</Button>
          </div>
        ) : <p role="status">{t("loading")}</p>}
        <div className="mt-4"><SignOutButton /></div>
      </div>
    </>
  );
}

function ProfileEditor({ profile }: { profile: Profile }) {
  const t = useTranslations("Profile");
  const { save, saving } = usePlayerProfile();
  const noticeId = useId();
  const tooltipId = useId();
  const [draft, setDraft] = useState<string>();
  const [language, setLanguage] = useState<Profile["language"]>();
  const [status, setStatus] = useState<"ready" | "invalidNick" | "saved" | "saveError">("ready");
  const nick = draft ?? profile.nick ?? "";

  async function saveProfile(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saving) return;
    if (draft !== undefined && !nick.trim()) {
      setStatus("invalidNick");
      return;
    }
    try {
      await save({ ...(draft !== undefined ? { nick: nick.trim() } : {}), language: language ?? profile.language });
      setDraft(undefined);
      setLanguage(undefined);
      setStatus("saved");
    } catch {
      setStatus("saveError");
    }
  }

  return (
    <div className="space-y-4">
      <dl className="grid grid-cols-[1fr_1.5fr] gap-3 bg-memory p-4 text-sm">
        <div>
          <dt>{t("points")}</dt>
          <dd className="text-xl font-bold">{profile.points}</dd>
        </div>
        <div>
          <dt className="flex items-center gap-2">
            {t("level")}
            <span className="group relative">
              <button type="button" aria-label={t("levelRanges")} aria-describedby={tooltipId} className="grid size-6 place-items-center rounded-full border border-foreground font-bold">?</button>
              <span id={tooltipId} role="tooltip" className="pointer-events-none absolute top-full right-0 z-10 mt-1 hidden w-52 rounded bg-foreground p-3 text-xs leading-relaxed text-white group-hover:block group-focus-within:block">
                {t("ranges")}
              </span>
            </span>
          </dt>
          <dd className="text-lg font-bold wrap-anywhere">{t(profile.level)}</dd>
        </div>
      </dl>
      <form onSubmit={saveProfile} className="grid gap-4" aria-busy={saving}>
        <label className="grid gap-1.5 text-sm font-semibold">
          {t("nick")}
          <input autoComplete="nickname" className="field" value={nick} maxLength={30} disabled={saving}
            aria-invalid={status === "invalidNick"} aria-describedby={noticeId}
            onChange={(event) => { setDraft(event.target.value); setStatus("ready"); }} />
        </label>
        <label className="grid gap-1.5 text-sm font-semibold">
          {t("language")}
          <select className="field" value={language ?? profile.language} disabled={saving}
            onChange={(event) => { setLanguage(event.target.value === "en" ? "en" : "es"); setStatus("ready"); }}>
            <option value="es">Español</option>
            <option value="en">English</option>
          </select>
        </label>
        <Button type="submit" className="w-full" disabled={saving}>{saving ? t("saving") : t("save")}</Button>
        <p id={noticeId} role="status" className={status === "saved" ? "text-sm" : "text-sm text-destructive"}>
          {status !== "ready" && t(status)}
        </p>
      </form>
    </div>
  );
}
