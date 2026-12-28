"use client";

import { Copy } from "lucide-react";
import { useTranslations } from "next-intl";
import { useState } from "react";
import { Button } from "@/components/ui/button";

export function WaitingRoom({ code }: { code: string }) {
  const t = useTranslations("Session");
  const lobby = useTranslations("Lobby");
  const [feedback, setFeedback] = useState<"copied" | "copyFailed" | null>(null);

  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
      setFeedback("copied");
    } catch {
      setFeedback("copyFailed");
    }
  }

  return (
    <section className="grid min-w-0 gap-2 border border-border p-3">
      <p className="text-xs font-semibold">{lobby("code")}</p>
      <div className="flex flex-wrap items-center gap-3">
        <p className="select-all font-mono text-2xl font-bold tracking-widest">{code}</p>
        <Button variant="outline" onClick={copy}><Copy />{t("copy")}</Button>
      </div>
      <p role="status" className="text-xs empty:hidden">{feedback && t(feedback)}</p>
    </section>
  );
}
