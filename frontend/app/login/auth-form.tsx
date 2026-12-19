"use client";

import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { authenticate, type AuthMode } from "./auth";
import { messages } from "./messages";

const inputClass = "h-10 w-full rounded-lg border border-input bg-background px-3 text-base focus-visible:outline-2 focus-visible:outline-ring";

export function AuthForm() {
  const [language, setLanguage] = useState<"es" | "en">("es");
  const [mode, setMode] = useState<AuthMode>("login");
  const [loading, setLoading] = useState(false);
  const [notice, setNotice] = useState<keyof typeof messages.es | null>(null);
  const t = messages[language];
  const nextMode = mode === "login" ? "register" : "login";

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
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
    <section lang={language} className="space-y-5 rounded-xl border bg-card p-5 shadow-sm">
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-xl font-semibold">{t[mode]}</h2>
        <Button
          type="button"
          variant="ghost"
          lang={language === "es" ? "en" : "es"}
          onClick={() => setLanguage(language === "es" ? "en" : "es")}
        >
          {language === "es" ? "English" : "Español"}
        </Button>
      </div>
      <form key={mode} method="post" noValidate onSubmit={handleSubmit} aria-busy={loading}>
        <fieldset disabled={loading} className="space-y-4">
          <label className="grid gap-2 text-sm font-medium">
            {t.email}
            <input id="email" name="email" type="email" autoComplete="email" required className={inputClass} />
          </label>
          <label className="grid gap-2 text-sm font-medium">
            {t.password}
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
            {loading ? t.loading : t[mode]}
          </Button>
        </fieldset>
      </form>
      <p role="status" className={notice === "confirmEmail" ? "text-sm" : "text-sm text-destructive empty:hidden"}>
        {notice && t[notice]}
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
        {t[nextMode]}
      </Button>
    </section>
  );
}
