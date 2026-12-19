import { Button } from "@/components/ui/button";

export default function Home() {
  return (
    <main className="mx-auto max-w-xl space-y-4 p-8">
      <h1 className="text-3xl font-bold">Salón de Juegos</h1>
      <Button disabled>Alojar partida</Button>
    </main>
  );
}