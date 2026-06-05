export default function Toggle({ label, value, onChange }) {
  return (
    <button
      type="button"
      onClick={() => onChange(!value)}
      className={`flex w-full items-center justify-between border px-4 py-3 text-sm transition ${
        value
          ? "border-accent bg-panel text-highlight"
          : "border-border bg-ink text-highlight/70"
      }`}
    >
      <span>{label}</span>
      <span className={`flex items-center gap-2 text-xs font-mono uppercase ${
        value ? "text-accent" : "text-muted"
      }`}>
        <span
          className={`h-3 w-3 border ${
            value ? "border-accent bg-accent" : "border-border bg-transparent"
          }`}
        />
        {value ? "On" : "Off"}
      </span>
    </button>
  );
}
