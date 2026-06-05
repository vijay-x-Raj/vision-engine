import { useEffect, useMemo, useRef, useState } from "react";

const WS_BASE =
  process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000/ws/stream";

export default function VideoStream({ config, onStats }) {
  const [status, setStatus] = useState("idle");
  const [src, setSrc] = useState("");
  const urlRef = useRef("");
  const statusTone =
    status === "streaming"
      ? "text-accent"
      : status === "error"
        ? "text-alert"
        : "text-muted";

  const wsUrl = useMemo(() => {
    if (!config.videoId) {
      return "";
    }
    const params = new URLSearchParams({
      video: config.videoId,
      objects: config.objects ? "1" : "0",
      tracking: config.tracking ? "1" : "0",
      skip: String(config.frameSkip || 0),
      fps: "30",
    });
    return `${WS_BASE}?${params.toString()}`;
  }, [config]);

  useEffect(() => {
    if (!wsUrl) {
      return undefined;
    }
    const ws = new WebSocket(wsUrl);
    ws.binaryType = "arraybuffer";
    setStatus("connecting");

    ws.onopen = () => setStatus("streaming");
    ws.onerror = () => setStatus("error");
    ws.onclose = () => setStatus("closed");

    ws.onmessage = (event) => {
      if (typeof event.data === "string") {
        try {
          const payload = JSON.parse(event.data);
          if (payload.type === "stats") {
            onStats(payload);
          }
        } catch (err) {
          return;
        }
        return;
      }
      const blob = new Blob([event.data], { type: "image/jpeg" });
      const nextUrl = URL.createObjectURL(blob);
      if (urlRef.current) {
        URL.revokeObjectURL(urlRef.current);
      }
      urlRef.current = nextUrl;
      setSrc(nextUrl);
    };

    return () => {
      ws.close();
      if (urlRef.current) {
        URL.revokeObjectURL(urlRef.current);
        urlRef.current = "";
      }
    };
  }, [wsUrl, onStats]);

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between text-xs font-mono uppercase tracking-[0.35em] text-muted">
        <span>Live Stream</span>
        <span className={statusTone}>{status}</span>
      </div>
      <div className="aspect-video w-full overflow-hidden border border-border bg-panel shadow-frame">
        {src ? (
          <img
            src={src}
            alt="Processed video"
            className="h-full w-full object-cover"
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center text-sm text-muted">
            Select a video to start streaming
          </div>
        )}
      </div>
    </div>
  );
}
