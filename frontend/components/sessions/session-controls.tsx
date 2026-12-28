"use client";

import { useTranslations } from "next-intl";
import { useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import type { LifecycleAction, SessionProjection } from "@/lib/api/sessions";

type Props = {
  status: SessionProjection["status"];
  viewerSeat: SessionProjection["viewer_seat"];
  disabled: boolean;
  onAct: (type: Exclude<LifecycleAction, "advance">) => void;
};

// Ofrece transiciones según el estado de la sesión y requiere confirmación para cancelarla.
export function SessionControls({ status, viewerSeat, disabled, onAct }: Props) {
  const t = useTranslations("Session");
  const [confirming, setConfirming] = useState(false);
  // Guarda la referencia del botón para recuperar el foco al cerrar la confirmación.
  const cancelButton = useRef<HTMLButtonElement>(null);

  // Solo el anfitrión puede cancelar una sesión que todavía espera al invitado.
  const canCancel = status === "active" || status === "suspended" || (status === "waiting" && viewerSeat === 0);
  if (!canCancel) return null;

  function close() {
    setConfirming(false);
    // Espera al siguiente render para enfocar el botón que vuelve a aparecer.
    requestAnimationFrame(() => cancelButton.current?.focus());
  }

  // La cancelación es definitiva, por eso requiere una segunda interacción.
  if (confirming) {
    return (
      <section
        role="alertdialog"
        aria-labelledby="cancel-title"
        aria-describedby="cancel-body"
        className="space-y-3 rounded-xl border border-destructive/40 bg-card p-4"
        onKeyDown={/* Escape permite cerrar la confirmación usando el teclado. */ (event) => event.key === "Escape" && close()}
      >
        <h2 id="cancel-title" className="font-semibold">{t("cancelTitle")}</h2>
        <p id="cancel-body" className="text-sm text-muted-foreground">{t("cancelBody")}</p>
        <div className="flex flex-wrap gap-2">
          <Button type="button" variant="outline" autoFocus disabled={disabled} onClick={close}>
            {t("keepSession")}
          </Button>
          <Button
            type="button"
            variant="destructive"
            disabled={disabled}
            onClick={() => {
              // Solo la confirmación envía la acción definitiva al servidor.
              setConfirming(false);
              onAct("cancel");
            }}
          >
            {t("confirmCancel")}
          </Button>
        </div>
      </section>
    );
  }

  return (
    <div role="group" aria-label={t("sessionActions")} className="flex flex-wrap gap-2">
      {status === "active" && (
        <Button type="button" variant="outline" disabled={disabled} onClick={/* Solicita la pausa sin cambiar localmente el tablero. */ () => onAct("suspend")}>
          {t("suspend")}
        </Button>
      )}
      {status === "suspended" && (
        <Button type="button" disabled={disabled} onClick={/* La reanudación recupera el estado de la sesión conservada. */ () => onAct("resume")}>
          {t("resume")}
        </Button>
      )}
      <Button ref={cancelButton} type="button" variant="destructive" disabled={disabled} onClick={/* Abre la confirmación antes de enviar una cancelación. */ () => setConfirming(true)}>
        {t("cancelSession")}
      </Button>
    </div>
  );
}
