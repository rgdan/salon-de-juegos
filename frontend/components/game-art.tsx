// Ilustración decorativa reutilizada en acceso, salón y sala de espera; no representa una jugada real.
export function GameArt({ className = "" }: { className?: string }) {
  return (
    // aria-hidden evita que un lector de pantalla anuncie los símbolos decorativos.
    <div className={`poster-art ${className}`} aria-hidden="true">
      <div className="poster-tokens"><span>●</span><span>◆</span></div>
      <div className="poster-cards"><span>✳</span><span>●</span><span>●</span><span>✳</span></div>
    </div>
  );
}
