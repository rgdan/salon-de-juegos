"use client";

import { useLocale } from "next-intl";
import { setGuestLanguage } from "@/lib/language";

// El acceso usa la preferencia local; al iniciar sesión el idioma viene del perfil.
export function LanguageSelector() {
  const locale = useLocale();
  // El botón muestra el otro idioma disponible y cambia la preferencia del invitado.
  const target = locale === "es" ? "en" : "es";
  return (
    <button type="button" className="min-h-11 px-2 text-sm font-semibold" onClick={/* La preferencia se guarda localmente antes de iniciar sesión. */ () => setGuestLanguage(target)}>
      {target === "en" ? "English" : "Español"}
    </button>
  );
}
