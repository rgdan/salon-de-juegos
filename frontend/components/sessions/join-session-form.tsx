"use client";

import { useTranslations } from "next-intl";
import { useId, useState, type SubmitEvent } from "react";
import { Button } from "@/components/ui/button";
import { joinSession } from "@/lib/api/sessions";
import type { Admission } from "./use-session-admission";

// El código sirve para ingresar; tras la respuesta se navega a la sesión por su UUID.
export function JoinSessionForm({ admission }: { admission: Admission }) {
  const t = useTranslations("Lobby");
  const messageId = useId();
  const [code, setCode] = useState("");
  const [invalid, setInvalid] = useState(false);
  const { sending, error, submit, clearError } = admission;

  // Normaliza el código antes de enviar para aceptar letras minúsculas y espacios exteriores.
  function join(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    // El formato se comprueba antes de consultar el código al servidor.
    const trimmed = code.trim();
    if (!/^[a-zA-Z0-9]{6}$/.test(trimmed)) {
      setInvalid(true);
      return;
    }
    // El hook controla el envío y navega al ID devuelto por Django.
    void submit(async () => {
      const session = await joinSession(trimmed.toUpperCase());
      setCode("");
      return session;
    });
  }

  return (
    <form onSubmit={join} aria-busy={sending} className="space-y-3">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-end">
        <label className="grid min-w-0 flex-1 gap-2 text-sm font-medium">
          {t("code")}
          <input
            className="field font-mono uppercase tracking-widest"
            autoComplete="off"
            spellCheck={false}
            placeholder="K7M2Q9"
            value={code}
            disabled={sending}
            aria-invalid={invalid}
            aria-describedby={invalid || error ? messageId : undefined}
            onChange={(event) => {
              // Guarda lo escrito en el campo y elimina errores asociados al código anterior.
              setCode(event.target.value);
              setInvalid(false);
              clearError();
            }}
          />
        </label>
        <Button type="submit" className="min-h-11" disabled={sending}>
          {sending ? t("joining") : t("join")}
        </Button>
      </div>
      {/* El mismo área de feedback muestra errores locales de formato o respuestas del API. */}
      {(invalid || error) && (
        <p id={messageId} className="text-sm text-destructive" role="alert">
          {invalid ? t("codeFormat") : error}
        </p>
      )}
    </form>
  );
}
