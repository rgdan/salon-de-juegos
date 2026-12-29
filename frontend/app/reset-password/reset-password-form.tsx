"use client";

import { useState, type SubmitEvent } from "react";
import { useTranslations } from "next-intl";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { createClient } from "@/lib/supabase/client";
import { validatePassword, type PasswordError } from "@/lib/password";
import { AuthPanel } from "../login/auth-panel";

type Notice = PasswordError | "missingPassword" | "passwordMismatch" | "weakPassword" | "samePassword" | "rateLimit" | "recoveryInvalid" | "failure";

// Supabase valida la contraseña y la sesión; el formulario comprueba que ambas entradas coincidan.
export function ResetPasswordForm({ valid, email }: { valid: boolean; email: string }) {
  const t = useTranslations("Auth");
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [notice, setNotice] = useState<Notice | null>(null);
  const [saved, setSaved] = useState(false);

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (loading) return;
    const values = new FormData(event.currentTarget);
    const password = String(values.get("password") ?? "");
    if (!password) return setNotice("missingPassword");
    const validationError = validatePassword(password, email);
    if (validationError) return setNotice(validationError);
    if (password !== values.get("confirmation")) return setNotice("passwordMismatch");

    setNotice(null);
    setLoading(true);
    try {
      const { error } = await createClient().auth.updateUser({ password });
      if (!error) {
        setSaved(true);
      } else if (error.status === 429) {
        setNotice("rateLimit");
      } else if (error.code === "weak_password") {
        setNotice("weakPassword");
      } else if (error.code === "same_password") {
        setNotice("samePassword");
      } else if (error.status === 401 || error.code === "session_not_found") {
        setNotice("recoveryInvalid");
      } else {
        setNotice("failure");
      }
    } catch {
      setNotice("failure");
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthPanel>
      <h2 className="text-[clamp(2.2rem,4vw,3.5rem)] font-black leading-none tracking-[-.05em]">{t("resetTitle")}</h2>
      {saved ? (
        <>
          <p role="status">{t("passwordUpdated")}</p>
          <Button onClick={() => router.push("/")}>{t("continueToRoom")}</Button>
        </>
      ) : !valid || notice === "recoveryInvalid" ? (
        <>
          <p role="alert" className="text-destructive">{t("recoveryInvalid")}</p>
          <Button onClick={() => router.push("/login")}>{t("login")}</Button>
        </>
      ) : (
        <>
          <p className="text-muted-foreground">{t("resetIntro")}</p>
          <form noValidate onSubmit={handleSubmit} aria-busy={loading}>
            <fieldset disabled={loading} className="space-y-4">
              <label className="grid gap-2 text-sm font-medium">
                {t("newPassword")}
                <input name="password" type="password" autoComplete="new-password" required className="field" />
              </label>
              <label className="grid gap-2 text-sm font-medium">
                {t("confirmPassword")}
                <input name="confirmation" type="password" autoComplete="new-password" required className="field" />
              </label>
              <p className="text-sm text-muted-foreground">{t("passwordRequirements")}</p>
              <Button type="submit" className="min-h-11 w-full">{t(loading ? "loading" : "savePassword")}</Button>
            </fieldset>
          </form>
          <p role="status" className="text-sm text-destructive empty:hidden">{notice && t(notice)}</p>
        </>
      )}
    </AuthPanel>
  );
}
