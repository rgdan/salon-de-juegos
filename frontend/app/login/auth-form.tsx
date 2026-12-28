"use client";

import { useTranslations } from "next-intl";
import { useState, type SubmitEvent } from "react";
import { Button } from "@/components/ui/button";
import { GameArt } from "@/components/game-art";
import { authenticate, type AuthMode } from "./auth";

type AuthNotice = Exclude<Awaited<ReturnType<typeof authenticate>>, "success"> | "missingPassword";

const inputClass = "field";

export function AuthForm() {
  const t = useTranslations("Auth");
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
    <div className="grid flex-1 md:grid-cols-[1.1fr_.9fr]">
      <section className="flex min-h-70 flex-col justify-between gap-5 overflow-hidden bg-primary p-[5%] text-white md:min-h-[75vh] md:p-[9%]">
        <p className="text-xs font-bold tracking-widest">SALÓN DE JUEGOS</p>
        <h1 className="max-w-[10ch] text-[clamp(2.8rem,8vw,8rem)] font-black uppercase leading-[.94] tracking-[-.07em]">{t("poster")}</h1>
        <GameArt className="ml-auto max-w-[135px] md:max-w-[380px]" />
        <p className="text-xs font-bold tracking-wide">{t("games")}</p>
      </section>
      <section className="grid place-items-center px-[5%] py-10 md:px-[8%]">
        <div className="grid w-full max-w-[410px] gap-5">
          <h2 className="text-[clamp(2.2rem,4vw,3.5rem)] font-black leading-none tracking-[-.05em]">{t(mode)}</h2>
          <p className="text-muted-foreground">{t("intro")}</p>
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
              <Button type="submit" disabled={loading} className="min-h-11 w-full">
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
        </div>
      </section>
    </div>
  );
}
