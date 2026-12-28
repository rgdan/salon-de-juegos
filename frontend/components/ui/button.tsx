import type { ComponentProps } from "react";

// Las variantes definen jerarquía visual sin modificar la semántica del botón.
const variants = {
  default: "border-transparent bg-primary text-primary-foreground hover:bg-primary/90",
  outline: "border-border bg-background text-foreground hover:bg-muted",
  ghost: "border-transparent text-foreground hover:bg-muted",
  destructive: "border-destructive text-destructive hover:bg-destructive/10",
};

const sizes = {
  default: "min-h-10 px-4",
  sm: "min-h-8 px-3 text-xs",
  icon: "size-10",
};

type Props = ComponentProps<"button"> & {
  variant?: keyof typeof variants;
  size?: keyof typeof sizes;
};

// Conserva la semántica y los atributos del botón nativo con estilos comunes.
export function Button({ variant = "default", size = "default", className = "", type = "button", ...props }: Props) {
  // El tipo por defecto evita que un control auxiliar envíe accidentalmente un formulario.
  return (
    <button
      type={type}
      className={`inline-flex items-center justify-center gap-2 rounded border text-sm font-semibold transition-transform hover:-translate-y-0.5 active:scale-[.98] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring disabled:pointer-events-none disabled:opacity-50 motion-reduce:transform-none [&_svg]:size-4 ${variants[variant]} ${sizes[size]} ${className}`}
      {...props}
    />
  );
}
