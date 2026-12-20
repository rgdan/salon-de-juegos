import { request } from "./client";

export type PlayerProfile = {
  nick: string | null;
  language: "es" | "en";
  points: number;
  level: "beginner" | "intermediate" | "advanced";
};

export function getProfile() {
  return request<PlayerProfile>("/me/");
}

export function updateProfile(changes: { nick?: string; language?: PlayerProfile["language"] }) {
  return request<PlayerProfile>("/me/", changes, "PATCH");
}
