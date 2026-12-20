"use client";

import { useTranslations } from "next-intl";
import { useId, useState, type SubmitEvent } from "react";
import { Button } from "@/components/ui/button";
import type { PlayerProfile as Profile } from "@/lib/api/profile";
import { usePlayerProfile } from "@/lib/player-profile";

export function PlayerProfile() {
  const t = useTranslations("Profile");
  const { userId, profile, error } = usePlayerProfile();
  if (!profile) {
    return error ? (
      <p role="alert" className="text-sm text-destructive">{t("loadError")}</p>
    ) : <p role="status">{t("loading")}</p>;
  }

  return <ProfileEditor key={userId} profile={profile} />;
}

function ProfileEditor({ profile }: { profile: Profile }) {
  const t = useTranslations("Profile");
  const { save, saving } = usePlayerProfile();
  const noticeId = useId();
  const [draft, setDraft] = useState<string>();
  const nick = draft ?? profile.nick ?? "";
  const [status, setStatus] = useState<
    "ready" | "invalidNick" | "saving" | "saved" | "saveError"
  >("ready");

  async function saveNick(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saving) return;
    if (!nick.trim()) {
      setStatus("invalidNick");
      return;
    }
    setStatus("saving");
    try {
      await save({ nick: nick.trim() });
      setDraft(undefined);
      setStatus("saved");
    } catch {
      setStatus("saveError");
    }
  }

  const error = status === "invalidNick" || status === "saveError";
  return (
    <section className="space-y-4 rounded-xl border bg-card p-5 shadow-sm">
      <h2 className="text-xl font-semibold wrap-anywhere">
        {profile.nick ? t("greeting", { nick: profile.nick }) : t("title")}
      </h2>
      <dl className="grid gap-3 text-sm sm:grid-cols-3">
        <div>
          <dt className="text-muted-foreground">{t("language")}</dt>
          <dd>{t(profile.language)}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">{t("points")}</dt>
          <dd>{profile.points}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">{t("level")}</dt>
          <dd>{t(profile.level)}</dd>
        </div>
      </dl>
      <form onSubmit={saveNick} className="space-y-2">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-end">
          <label className="grid min-w-0 flex-1 gap-2 text-sm font-medium">
            {t("nick")}
            <input
              autoComplete="nickname"
              className="h-10 rounded-lg border border-input bg-background px-3 text-base focus-visible:outline-2 focus-visible:outline-ring min-w-0"
              value={nick}
              maxLength={30}
              disabled={status === "saving"}
              aria-invalid={status === "invalidNick"}
              aria-describedby={noticeId}
              onChange={(event) => {
                setDraft(event.target.value);
                setStatus("ready");
              }}
            />
          </label>
          <Button className="h-10" type="submit" disabled={saving}>
            {status === "saving" ? t("saving") : t("save")}
          </Button>
        </div>
        <p id={noticeId} role="status" className={error ? "text-sm text-destructive" : "text-sm"}>
          {(error || status === "saved") && t(status)}
        </p>
      </form>
    </section>
  );
}
