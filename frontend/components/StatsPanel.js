export default function StatsPanel({ stats }) {
  const counts = stats.counts || {};
  return (
    <div className="surface reveal reveal-delay-2 p-6">
      <p className="text-xs font-mono uppercase tracking-[0.45em] text-muted">
        Detection Stats
      </p>
      <div className="mt-6 grid grid-cols-2 gap-4 text-sm">
        <div className="border border-border bg-ink p-4">
          <div className="text-xs font-mono uppercase text-muted">FPS</div>
          <div className="mt-2 text-2xl font-semibold text-accent">
            {stats.fps ? stats.fps.toFixed(1) : "0.0"}
          </div>
        </div>
        <div className="border border-border bg-ink p-4">
          <div className="text-xs font-mono uppercase text-muted">Objects</div>
          <div className="mt-2 text-2xl font-semibold">
            {Object.values(counts).reduce((a, b) => a + b, 0)}
          </div>
        </div>
      </div>
      <div className="mt-6 space-y-2 text-sm text-highlight/70">
        {Object.keys(counts).length === 0 && (
          <div className="text-muted">No detections yet.</div>
        )}
        {Object.entries(counts).map(([label, value]) => (
          <div key={label} className="flex justify-between border-b border-border pb-2">
            <span className="capitalize text-highlight/80">{label}</span>
            <span className="font-mono text-highlight">{value}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
