"use client";

import { useTranslations } from "next-intl";
import { useId, useState, type SubmitEvent } from "react";
import { Button } from "@/components/ui/button";
import { joinSession } from "@/lib/api/sessions";
import type { Admission } from "./use-session-admission";

export function JoinSessionForm({ admission }: { admission: Admission }) {
  const t = useTranslations("Lobby");
  const messageId = useId();
  const [code, setCode] = useState("");
  const [invalid, setInvalid] = useState(false);
  const { sending, error, submit, clearError } = admission;

  function join(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = code.trim();
    if (!/^[a-zA-Z0-9]{6}$/.test(trimmed)) {
      setInvalid(true);
      return;
    }
    void submit(async () => {
      const session = await joinSession(trimmed.toUpperCase());
      setCode("");
      return session;
    });
  }

  return (
    <form onSubmit={join} aria-busy={sending} className="space-y-2 border-t pt-4">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-end">
        <label className="grid min-w-0 flex-1 gap-2 text-sm font-medium">
          {t("code")}
          <input
            className="h-10 min-w-0 rounded-lg border border-input bg-background px-3 font-mono text-base uppercase tracking-widest focus-visible:outline-2 focus-visible:outline-ring"
            autoComplete="off"
            spellCheck={false}
            placeholder="K7M2Q9"
            value={code}
            disabled={sending}
            aria-invalid={invalid}
            aria-describedby={invalid || error ? messageId : undefined}
            onChange={(event) => {
              setCode(event.target.value);
              setInvalid(false);
              clearError();
            }}
          />
        </label>
        <Button type="submit" variant="outline" className="h-10" disabled={sending}>
          {sending ? t("joining") : t("join")}
        </Button>
      </div>
      {(invalid || error) && (
        <p id={messageId} className="text-sm text-destructive" role="alert">
          {invalid ? t("codeFormat") : error}
        </p>
      )}
    </form>
  );
}
