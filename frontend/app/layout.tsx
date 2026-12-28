import type { Metadata } from "next";
import { LanguageProvider } from "@/lib/language";
import { ProfileProvider } from "@/lib/player-profile";
import { AppHeader } from "@/components/app-header";
import "./globals.css";

export const metadata: Metadata = {
  title: "Salón de Juegos",
  description: "Salón de juegos para dos jugadores.",
};

// El proveedor de perfil permanece montado al navegar para compartir identidad e idioma.
export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="es" className="h-full antialiased">
      <body className="flex min-h-full flex-col">
        {/* El idioma depende del perfil, por eso el proveedor de perfil envuelve al de traducciones. */}
        <ProfileProvider>
          <LanguageProvider>
            <AppHeader />
            {children}
            <footer className="mt-auto flex flex-wrap justify-between gap-3 bg-foreground px-[5%] py-6 text-[10px] font-bold tracking-[.08em] text-background">
              <span>SALÓN DE JUEGOS</span><span>Proyecto de Diseño de Software</span>
            </footer>
          </LanguageProvider>
        </ProfileProvider>
      </body>
    </html>
  );
}
