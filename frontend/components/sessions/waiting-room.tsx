"use client";

import { Copy } from "lucide-react";
import { useTranslations } from "next-intl";
import { useState } from "react";
import { Button } from "@/components/ui/button";

export function WaitingRoom({ code }: { code: string }) {
  const t = useTranslations("Session");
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
    <section className="space-y-4 rounded-xl border bg-card p-5 text-center shadow-sm">
      <p className="text-sm text-muted-foreground">{t("invite")}</p>
      <p className="select-all font-mono text-3xl font-bold tracking-widest">{code}</p>
      <Button type="button" onClick={copy}><Copy />{t("copy")}</Button>
      <p role="status" className="text-sm">{feedback && t(feedback)}</p>
    </section>
  );
}
