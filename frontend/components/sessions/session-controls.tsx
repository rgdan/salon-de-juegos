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

// Botones de sesión según su estado. Las reglas finales las valida el backend; aquí solo se
// ofrece lo que corresponde: activa se suspende o cancela, suspendida se reanuda o cancela y en
// espera solo el anfitrión (asiento 0) cancela. Una sesión cancelada o terminada no ofrece nada.
export function SessionControls({ status, viewerSeat, disabled, onAct }: Props) {
  const t = useTranslations("Session");
  const [confirming, setConfirming] = useState(false);
  const cancelButton = useRef<HTMLButtonElement>(null);

  const canCancel = status === "active" || status === "suspended" || (status === "waiting" && viewerSeat === 0);
  if (!canCancel) return null;

  function close() {
    setConfirming(false);
    // El foco vuelve al botón que abrió la confirmación.
    requestAnimationFrame(() => cancelButton.current?.focus());
  }

  if (confirming) {
    return (
      <section
        role="alertdialog"
        aria-labelledby="cancel-title"
        aria-describedby="cancel-body"
        className="space-y-3 rounded-xl border border-destructive/40 bg-card p-4"
        onKeyDown={(event) => event.key === "Escape" && close()}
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
        <Button type="button" variant="outline" disabled={disabled} onClick={() => onAct("suspend")}>
          {t("suspend")}
        </Button>
      )}
      {status === "suspended" && (
        <Button type="button" disabled={disabled} onClick={() => onAct("resume")}>
          {t("resume")}
        </Button>
      )}
      <Button ref={cancelButton} type="button" variant="destructive" disabled={disabled} onClick={() => setConfirming(true)}>
        {t("cancelSession")}
      </Button>
    </div>
  );
}
