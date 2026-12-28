export function GameArt({ className = "" }: { className?: string }) {
  return (
    <div className={`poster-art ${className}`} aria-hidden="true">
      <div className="poster-tokens"><span>●</span><span>◆</span></div>
      <div className="poster-cards"><span>✳</span><span>●</span><span>●</span><span>✳</span></div>
    </div>
  );
}
