import { useRef, useState } from "react";
import Toggle from "./Toggle";
import { uploadVideo } from "../lib/api";

export default function Controls({
  videos,
  selected,
  onSelect,
  onRefresh,
  objects,
  tracking,
  frameSkip,
  setObjects,
  setTracking,
  setFrameSkip,
}) {
  const [status, setStatus] = useState("");
  const [dragActive, setDragActive] = useState(false);
  const inputRef = useRef(null);

  const handleUpload = async (file) => {
    if (!file) {
      return;
    }
    setStatus("Uploading...");
    try {
      await uploadVideo(file);
      setStatus("Uploaded");
      onRefresh();
    } catch (err) {
      setStatus(err?.message || "Upload failed");
    }
  };

  const handleInputChange = (event) => {
    const file = event.target.files?.[0];
    handleUpload(file);
  };

  const handleDrop = (event) => {
    event.preventDefault();
    setDragActive(false);
    const file = event.dataTransfer.files?.[0];
    handleUpload(file);
  };

  return (
    <div className="surface reveal reveal-delay-1 p-6">
      <p className="text-xs font-mono uppercase tracking-[0.45em] text-muted">
        Controls
      </p>
      <div className="mt-6 space-y-4">
        <div>
          <label className="text-xs font-mono uppercase text-muted">Video</label>
          <select
            className="mt-2 w-full border border-border bg-panel p-3 text-sm text-highlight outline-none transition focus:border-accent"
            value={selected}
            onChange={(event) => onSelect(event.target.value)}
          >
            {videos.map((video) => (
              <option key={video.id} value={video.id}>
                {video.name} ({video.source})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="text-xs font-mono uppercase text-muted">Upload</label>
          <div
            className={`mt-2 flex flex-col gap-3 border border-dashed px-4 py-6 text-sm transition ${
              dragActive
                ? "border-accent bg-accent/10 text-highlight"
                : "border-border bg-panel text-highlight/70"
            }`}
            onDragOver={(event) => {
              event.preventDefault();
              setDragActive(true);
            }}
            onDragLeave={(event) => {
              event.preventDefault();
              setDragActive(false);
            }}
            onDrop={handleDrop}
            role="button"
            tabIndex={0}
            onClick={() => inputRef.current?.click()}
            onKeyDown={(event) => {
              if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                inputRef.current?.click();
              }
            }}
          >
            <input
              ref={inputRef}
              type="file"
              accept="video/mp4"
              onChange={handleInputChange}
              className="hidden"
            />
            <div className="text-xs font-mono uppercase tracking-[0.25em] text-muted">
              Drag and drop MP4
            </div>
            <div className="text-xs text-muted">
              or click to browse files
            </div>
            {status && <div className="text-xs text-muted">{status}</div>}
          </div>
        </div>

        <div className="grid gap-3">
          <Toggle
            label="Object detection"
            value={objects}
            onChange={setObjects}
          />
          <Toggle
            label="Tracking (ByteTrack)"
            value={tracking}
            onChange={setTracking}
          />
        </div>

        <div>
          <label className="text-xs font-mono uppercase text-muted">
            Frame skip
          </label>
          <input
            type="range"
            min="0"
            max="5"
            value={frameSkip}
            onChange={(event) => setFrameSkip(Number(event.target.value))}
            className="mt-3 w-full accent-accent"
          />
          <div className="mt-1 text-xs text-muted">{frameSkip} frames</div>
        </div>
      </div>
    </div>
  );
}
