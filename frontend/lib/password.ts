export const minimumPasswordLength = 15;

// Las reglas se aplican al crear o cambiar una contraseña, nunca al iniciar sesión.
export function validatePassword(password: string, email: string) {
  if (password.toLowerCase() === email.trim().toLowerCase()) return "passwordMatchesEmail";
  if ([...password].length < minimumPasswordLength) return "passwordTooShort";
  const symbols = '!@#$%^&*()_+-=[]{};\'\\:"|<>?,./`~';
  if (!/[A-Z]/.test(password) || !/[a-z]/.test(password) || ![...password].some(character => symbols.includes(character))) {
    return "passwordCharacters";
  }
  return null;
}

export type PasswordError = NonNullable<ReturnType<typeof validatePassword>>;
