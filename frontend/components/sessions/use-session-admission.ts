"use client";

import { useRouter } from "next/navigation";
import { useRef, useState, useTransition } from "react";
import { ApiError } from "@/lib/api/client";
import type { SessionProjection } from "@/lib/api/sessions";
import { useErrorMessage } from "@/lib/language";

// Centraliza los errores y la navegación de las dos formas de ingresar al juego.
export function useSessionAdmission(onSuccess: () => void) {
  const router = useRouter();
  const errorMessage = useErrorMessage();
  const pending = useRef(false);
  const [sending, setSending] = useState(false);
  const [navigating, startTransition] = useTransition();
  const [error, setError] = useState<string | null>(null);

  async function submit(operation: () => Promise<SessionProjection>) {
    // Evita crear dos sesiones durante el envío o antes de completar la navegación.
    if (pending.current || navigating) return;
    pending.current = true;
    setSending(true);
    setError(null);
    try {
      const session = await operation();
      // Mantiene la admisión ocupada mientras Next.js completa la navegación.
      startTransition(() => {
        onSuccess();
        router.push(`/sessions/${encodeURIComponent(session.id)}`);
      });
    } catch (cause) {
      // Guarda la clave para traducir el error con el idioma vigente.
      setError(cause instanceof ApiError ? cause.code : "unknown");
    } finally {
      pending.current = false;
      setSending(false);
    }
  }

  return {
    submit,
    sending: sending || navigating,
    error: error && errorMessage(error),
    clearError: () => setError(null),
  };
}

export type Admission = ReturnType<typeof useSessionAdmission>;
