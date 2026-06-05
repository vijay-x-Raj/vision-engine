const VEHICLE_KEYS = ["car", "truck"];

function sumCounts(counts, keys) {
  return keys.reduce((total, key) => total + (counts[key] || 0), 0);
}

function densityFromTotal(total) {
  if (total <= 6) {
    return { label: "Low", tone: "text-accent" };
  }
  if (total <= 12) {
    return { label: "Medium", tone: "text-warn" };
  }
  return { label: "High", tone: "text-alert" };
}

export default function TrafficDensity({ stats }) {
  const counts = stats.counts || {};
  const session = stats.session || {};
  const vehicles = session.total_vehicles ?? sumCounts(counts, VEHICLE_KEYS);
  const pedestrians =
    session.total_pedestrians ?? ((counts.person || 0) + (counts.pedestrian || 0));
  const total = vehicles + pedestrians;
  const density = session.avg_traffic
    ? {
        label: session.avg_traffic,
        tone:
          session.avg_traffic === "High"
            ? "text-alert"
            : session.avg_traffic === "Medium"
              ? "text-warn"
              : "text-accent",
      }
    : densityFromTotal(total);

  return (
    <div className="surface reveal reveal-delay-2 p-6">
      <p className="text-xs font-mono uppercase tracking-[0.45em] text-muted">
        Traffic Density
      </p>
      <div className="mt-6 grid grid-cols-2 gap-4 text-sm">
        <div className="border border-border bg-panel p-4">
          <div className="text-xs font-mono uppercase text-muted">Vehicles</div>
          <div className="mt-2 text-2xl font-semibold text-highlight">
            {vehicles}
          </div>
        </div>
        <div className="border border-border bg-panel p-4">
          <div className="text-xs font-mono uppercase text-muted">Pedestrians</div>
          <div className="mt-2 text-2xl font-semibold text-highlight">
            {pedestrians}
          </div>
        </div>
      </div>
      <div className="mt-4 flex items-center justify-between border border-border bg-panel p-4 text-sm">
        <span className="text-xs font-mono uppercase text-muted">Density</span>
        <span className={`text-sm font-semibold ${density.tone}`}>
          {density.label}
        </span>
      </div>
      <div className="mt-4 text-xs text-muted">Total objects: {total}</div>
    </div>
  );
}
