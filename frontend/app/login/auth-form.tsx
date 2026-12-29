"use client";

import { useTranslations } from "next-intl";
import { useState, type SubmitEvent } from "react";
import { Button } from "@/components/ui/button";
import { validatePassword, type PasswordError } from "@/lib/password";
import { AuthPanel } from "./auth-panel";
import { authenticate, requestPasswordRecovery, type AuthMode } from "./auth";

type AuthNotice = Exclude<Awaited<ReturnType<typeof authenticate>>, "success"> | Awaited<ReturnType<typeof requestPasswordRecovery>> | "missingPassword" | PasswordError;

const inputClass = "field";

// Un mismo formulario sirve para ingresar, registrarse o recuperar el acceso, con estados de error propios de Supabase.
export function AuthForm() {
  const t = useTranslations("Auth");
  const [mode, setMode] = useState<AuthMode | "recover">("login");
  const [loading, setLoading] = useState(false);
  const [notice, setNotice] = useState<AuthNotice | null>(null);
  // El botón secundario siempre permite volver al inicio de sesión.
  const nextMode = mode === "login" ? "register" : "login";

  // La validación local evita enviar datos incompletos y enfoca el campo que necesita corrección.
  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (loading) return;
    // Los campos nativos aportan sus valores y reglas de required y email.
    const form = event.currentTarget;
    const email = form.querySelector<HTMLInputElement>("#email")!;
    const password = form.querySelector<HTMLInputElement>("#password");
    if (!email.validity.valid || (password && !password.validity.valid)) {
      const invalidEmail = !email.validity.valid;
      setNotice(invalidEmail ? "invalidEmail" : "missingPassword");
      (invalidEmail ? email : password)?.focus();
      return;
    }

    if (mode === "register") {
      const error = validatePassword(password!.value, email.value);
      if (error) {
        setNotice(error);
        password?.focus();
        return;
      }
    }

    // Limpia avisos previos y deshabilita el formulario durante la autenticación.
    setNotice(null);
    setLoading(true);
    const result = mode === "recover"
      ? await requestPasswordRecovery(email.value)
      : await authenticate(mode, email.value, password!.value);
    if (result === "success") {
      // La navegación completa aplica las nuevas cookies antes de cargar el salón.
      window.location.replace("/");
      return;
    }
    // Si falta confirmar el correo, se vacían las credenciales y se muestra el aviso.
    if (result === "confirmEmail") form.reset();
    setNotice(result);
    setLoading(false);
  }

  return (
    <AuthPanel>
      <h2 className="text-[clamp(2.2rem,4vw,3.5rem)] font-black leading-none tracking-[-.05em]">{t(mode)}</h2>
      <p className="text-muted-foreground">{t(mode === "recover" ? "recoveryIntro" : "intro")}</p>
      {/* Cambiar la clave del formulario limpia los campos al alternar el modo. */}
      <form key={mode} method="post" noValidate onSubmit={handleSubmit} aria-busy={loading}>
        <fieldset disabled={loading} className="space-y-4">
          <label className="grid gap-2 text-sm font-medium">
            {t("email")}
            <input id="email" name="email" type="email" autoComplete="email" required className={inputClass} />
          </label>
          {mode !== "recover" && (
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
          )}
          {mode === "register" && <p className="text-sm text-muted-foreground">{t("passwordRequirements")}</p>}
          {mode === "login" && (
            <button type="button" className="text-sm font-semibold text-primary underline underline-offset-4" onClick={() => {
              setNotice(null);
              setMode("recover");
            }}>
              {t("forgotPassword")}
            </button>
          )}
          <Button type="submit" disabled={loading} className="min-h-11 w-full">
            {t(loading ? "loading" : mode === "recover" ? "sendRecovery" : mode)}
          </Button>
        </fieldset>
      </form>
      <p role="status" className={notice === "confirmEmail" || notice === "recoverySent" ? "text-sm" : "text-sm text-destructive empty:hidden"}>
        {notice && t(notice)}
      </p>
      <Button
        type="button"
        variant="outline"
        className="w-full"
        disabled={loading}
        onClick={() => {
          // Descarta el aviso del modo anterior al mostrar el otro formulario.
          setNotice(null);
          setMode(nextMode);
        }}
      >
        {t(nextMode)}
      </Button>
    </AuthPanel>
  );
}
