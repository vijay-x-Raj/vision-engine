import { useState } from "react";
import { downloadReport, generateReport } from "../lib/api";

export default function ReportPanel() {
  const [report, setReport] = useState("");
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [downloading, setDownloading] = useState(false);

  const handleGenerate = async () => {
    setLoading(true);
    setError("");
    try {
      const payload = await generateReport();
      setReport(payload.report || "");
      setStats(payload.stats || null);
    } catch (err) {
      setError("Report generation failed");
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = async () => {
    setDownloading(true);
    setError("");
    try {
      const payload = await downloadReport();
      const blob = new Blob([payload.text], { type: "text/plain" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = payload.filename || "report.txt";
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError("Report download failed");
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div className="surface reveal reveal-delay-1 p-6">
      <div className="flex items-center justify-between">
        <p className="text-xs font-mono uppercase tracking-[0.45em] text-muted">
          Report
        </p>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleGenerate}
            disabled={loading}
            className="border border-border bg-panel px-4 py-2 text-xs font-mono uppercase tracking-[0.25em] text-highlight transition hover:border-accent disabled:opacity-60"
          >
            {loading ? "Generating" : "Generate"}
          </button>
          <button
            type="button"
            onClick={handleDownload}
            disabled={downloading}
            className="border border-border bg-panel px-4 py-2 text-xs font-mono uppercase tracking-[0.25em] text-highlight transition hover:border-accent disabled:opacity-60"
          >
            {downloading ? "Downloading" : "Download"}
          </button>
        </div>
      </div>

      {error && <div className="mt-4 text-xs text-alert">{error}</div>}

      {stats && (
        <div className="mt-4 grid grid-cols-2 gap-4 text-sm">
          <div className="border border-border bg-panel p-3">
            <div className="text-xs font-mono uppercase text-muted">Total Cars</div>
            <div className="mt-1 text-lg font-semibold text-highlight">
              {stats.total_cars}
            </div>
          </div>
          <div className="border border-border bg-panel p-3">
            <div className="text-xs font-mono uppercase text-muted">Total Trucks</div>
            <div className="mt-1 text-lg font-semibold text-highlight">
              {stats.total_trucks}
            </div>
          </div>
          <div className="border border-border bg-panel p-3">
            <div className="text-xs font-mono uppercase text-muted">Pedestrians</div>
            <div className="mt-1 text-lg font-semibold text-highlight">
              {stats.total_pedestrians}
            </div>
          </div>
          <div className="border border-border bg-panel p-3">
            <div className="text-xs font-mono uppercase text-muted">Avg Traffic</div>
            <div className="mt-1 text-lg font-semibold text-accent">
              {stats.avg_traffic}
            </div>
          </div>
        </div>
      )}

      {report && (
        <div className="mt-4 whitespace-pre-wrap border border-border bg-panel p-4 text-sm text-highlight">
          {report}
        </div>
      )}

      <div className="mt-3 text-[10px] text-muted">
        Report resets when a new video session starts.
      </div>
    </div>
  );
}
