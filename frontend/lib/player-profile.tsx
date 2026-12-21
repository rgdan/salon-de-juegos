"use client";

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import useSWR, { useSWRConfig } from "swr";
import { getProfile, updateProfile } from "@/lib/api/profile";
import { createClient } from "@/lib/supabase/client";

function useAccountProfile() {
  // undefined mientras Supabase resuelve la sesión, null para invitados.
  const [userId, setUserId] = useState<string | null>();
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    const { data } = createClient().auth.onAuthStateChange((_, session) => {
      // El login reemplaza la página al autenticar. El salón carga el perfil.
      setUserId(window.location.pathname === "/login" ? null : session?.user.id ?? null);
    });
    return () => data.subscription.unsubscribe();
  }, []);

  const { mutate } = useSWRConfig();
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
      // Una respuesta tardía pertenece a la cuenta que inició el cambio.
      await mutate(key, confirmed, { revalidate: false });
      return confirmed;
    } finally {
      setSaving(false);
    }
  }

  return { userId, profile, isValidating, error: !isValidating && error, retry: () => mutate(key), saving, save };
}

const ProfileContext = createContext<ReturnType<typeof useAccountProfile> | null>(null);

export function ProfileProvider({ children }: { children: ReactNode }) {
  const value = useAccountProfile();
  return <ProfileContext.Provider value={value}>{children}</ProfileContext.Provider>;
}

export function usePlayerProfile() {
  const value = useContext(ProfileContext);
  if (!value) throw new Error("Missing ProfileProvider");
  return value;
}
