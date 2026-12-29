import { createClient } from "@/lib/supabase/client";

export type AuthMode = "login" | "register";

// Normaliza las respuestas de Supabase a claves que el formulario puede traducir.
export async function authenticate(mode: AuthMode, email: string, password: string) {
  try {
    const { auth } = createClient();
    const credentials = { email: email.trim(), password };
    const { data, error } = mode === "login"
      ? await auth.signInWithPassword(credentials)
      : await auth.signUp(credentials);

    if (error) {
      if (error.status === 429) return "rateLimit";
      switch (error.code) {
        case "invalid_credentials": return "invalidCredentials";
        case "email_not_confirmed": return "unconfirmed";
        case "email_address_invalid": return "invalidEmail";
        case "weak_password": return "weakPassword";
        case "user_already_exists":
        case "email_exists": return "existingAccount";
        default: return "failure";
      }
    }

    // El registro puede requerir confirmación por correo antes de emitir una sesión.
    if (data.session) return "success";
    return mode === "register" ? "confirmEmail" : "failure";
  } catch {
    return "failure";
  }
}

// Supabase envía el correo y conserva la misma respuesta para cuentas inexistentes.
export async function requestPasswordRecovery(email: string) {
  try {
    const { error } = await createClient().auth.resetPasswordForEmail(email.trim(), {
      redirectTo: `${window.location.origin}/auth/recovery`,
    });
    if (!error || error.code === "user_not_found") return "recoverySent";
    if (error.status === 429) return "rateLimit";
    return "failure";
  } catch {
    return "failure";
  }
}
