"use client";

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import useSWR, { useSWRConfig } from "swr";
import { getProfile, updateProfile } from "@/lib/api/profile";
import { createClient } from "@/lib/supabase/client";

// Mantiene sincronizados el estado de autenticación, el perfil y la caché por cuenta.
function useAccountProfile() {
  // undefined significa autenticación pendiente; null identifica al invitado.
  const [userId, setUserId] = useState<string | null>();
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    const { data } = createClient().auth.onAuthStateChange((_, session) => {
      // El login navega al salón antes de cargar las preferencias del jugador.
      setUserId(window.location.pathname === "/login" ? null : session?.user.id ?? null);
    });
    return () => data.subscription.unsubscribe();
  }, []);

  const { mutate } = useSWRConfig();
  // La clave por usuario evita reutilizar el perfil de una cuenta anterior.
  const key = userId ? ["profile", userId] as const : null;
  const { data: profile, error, isValidating } = useSWR(
    key,
    ([, id]) => getProfile(id),
    { revalidateOnFocus: false, revalidateOnReconnect: false, shouldRetryOnError: false },
  );

  async function save(changes: Parameters<typeof updateProfile>[1]) {
    setSaving(true);
    try {
      if (!userId) throw new Error("Missing profile owner");
      const confirmed = await updateProfile(userId, changes);
      // Actualiza la clave que inició el guardado, incluso si cambió la cuenta.
      await mutate(key, confirmed, { revalidate: false });
      return confirmed;
    } finally {
      setSaving(false);
    }
  }

  return { userId, profile, isValidating, error: !isValidating && error, retry: () => mutate(key), saving, save };
}

const ProfileContext = createContext<ReturnType<typeof useAccountProfile> | null>(null);

// Comparte una sola consulta de perfil entre la cabecera y todas las pantallas.
export function ProfileProvider({ children }: { children: ReactNode }) {
  const value = useAccountProfile();
  return <ProfileContext.Provider value={value}>{children}</ProfileContext.Provider>;
}

// Obliga a los consumidores a vivir dentro del proveedor de perfil.
export function usePlayerProfile() {
  const value = useContext(ProfileContext);
  if (!value) throw new Error("Missing ProfileProvider");
  return value;
}
