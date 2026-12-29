import { createClient } from "@/lib/supabase/client";
import { ApiError, request } from "./client";

export type PlayerProfile = {
  nick: string | null;
  language: "es" | "en";
  points: number;
  level: "beginner" | "intermediate" | "advanced";
};

// La lectura admite un único reintento de autenticación si la identidad sigue vigente.
export async function getProfile(userId: string) {
  try {
    return await request<PlayerProfile>("/me/", undefined, "GET", userId);
  } catch (error) {
    if (!(error instanceof ApiError) || error.status !== 401) throw error;
    // Reintenta una lectura rechazada solo si Supabase confirma que sigue siendo la misma cuenta.
    const { data } = await createClient().auth.getUser();
    if (data.user?.id !== userId) throw error;
    return request<PlayerProfile>("/me/", undefined, "GET", userId);
  }
}

export function updateProfile(userId: string, changes: { nick?: string; language?: PlayerProfile["language"] }) {
  return request<PlayerProfile>("/me/", changes, "PATCH", userId);
}
