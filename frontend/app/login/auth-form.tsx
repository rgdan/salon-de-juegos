"use client";

import { useTranslations } from "next-intl";
import { useState, type SubmitEvent } from "react";
import { Button } from "@/components/ui/button";
import { authenticate, type AuthMode } from "./auth";

type AuthNotice = Exclude<Awaited<ReturnType<typeof authenticate>>, "success"> | "missingPassword";

const inputClass = "h-10 w-full rounded-lg border border-input bg-background px-3 text-base focus-visible:outline-2 focus-visible:outline-ring";

export function AuthForm() {
  const t = useTranslations("Auth");
  const common = useTranslations("Common");
  const [mode, setMode] = useState<AuthMode>("login");
  const [loading, setLoading] = useState(false);
  const [notice, setNotice] = useState<AuthNotice | null>(null);
  const nextMode = mode === "login" ? "register" : "login";

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (loading) return;
    const form = event.currentTarget;
    const email = form.querySelector<HTMLInputElement>("#email")!;
    const password = form.querySelector<HTMLInputElement>("#password")!;
    if (!email.validity.valid || !password.validity.valid) {
      const invalidEmail = !email.validity.valid;
      setNotice(invalidEmail ? "invalidEmail" : "missingPassword");
      (invalidEmail ? email : password).focus();
      return;
    }

    setNotice(null);
    setLoading(true);
    const result = await authenticate(mode, email.value, password.value);
    if (result === "success") {
      window.location.replace("/");
      return;
    }
    if (result === "confirmEmail") form.reset();
    setNotice(result);
    setLoading(false);
  }

  return (
    <>
      <h1 className="text-3xl font-bold">{common("title")}</h1>
      <section className="space-y-5 rounded-xl border bg-card p-5 shadow-sm">
        <h2 className="text-xl font-semibold">{t(mode)}</h2>
        <form key={mode} method="post" noValidate onSubmit={handleSubmit} aria-busy={loading}>
          <fieldset disabled={loading} className="space-y-4">
            <label className="grid gap-2 text-sm font-medium">
              {t("email")}
              <input id="email" name="email" type="email" autoComplete="email" required className={inputClass} />
            </label>
            <label className="grid gap-2 text-sm font-medium">
              {t("password")}
              <input
                id="password"
                name="password"
                type="password"
                autoComplete={mode === "login" ? "current-password" : "new-password"}
                required
                className={inputClass}
              />
            </label>
            <Button type="submit" disabled={loading} className="h-10 w-full">
              {loading ? t("loading") : t(mode)}
            </Button>
          </fieldset>
        </form>
        <p role="status" className={notice === "confirmEmail" ? "text-sm" : "text-sm text-destructive empty:hidden"}>
          {notice && t(notice)}
        </p>
        <Button
          type="button"
          variant="outline"
          className="w-full"
          disabled={loading}
          onClick={() => {
            setNotice(null);
            setMode(nextMode);
          }}
        >
          {t(nextMode)}
        </Button>
      </section>
    </>
  );
}
