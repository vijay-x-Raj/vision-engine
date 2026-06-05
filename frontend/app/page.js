"use client";

import { useEffect, useMemo, useState } from "react";
import Controls from "../components/Controls";
import ReportPanel from "../components/ReportPanel";
import StatsPanel from "../components/StatsPanel";
import TrafficDensity from "../components/TrafficDensity";
import VideoStream from "../components/VideoStream";
import { fetchVideos } from "../lib/api";

export default function Home() {
  const [videos, setVideos] = useState([]);
  const [selected, setSelected] = useState("");
  const [stats, setStats] = useState({ fps: 0, counts: {} });
  const [objects, setObjects] = useState(true);
  const [tracking, setTracking] = useState(false);
  const [frameSkip, setFrameSkip] = useState(0);

  useEffect(() => {
    fetchVideos().then((data) => {
      setVideos(data);
      if (data.length > 0) {
        setSelected(data[0].id);
      }
    });
  }, []);

  const config = useMemo(
    () => ({
      videoId: selected,
      objects,
      tracking,
      frameSkip,
    }),
    [selected, objects, tracking, frameSkip]
  );

  return (
    <div className="min-h-screen px-6 py-6">
      <div className="mb-6 flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-3">
          <p className="text-xs font-mono uppercase tracking-[0.5em] text-muted">
            [Vision Engine]
          </p>
          <p className="text-xs uppercase tracking-[0.35em] text-muted">
            Section // Live Inference
          </p>
          <h1 className="text-4xl font-semibold tracking-wide">
            Realtime Road Perception
          </h1>
        </div>
        <div className="text-right text-xs font-mono uppercase text-muted" />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[2.2fr_1fr]">
        <div className="flex flex-col gap-6">
          <div className="surface reveal p-6">
            <VideoStream config={config} onStats={setStats} />
          </div>
          <ReportPanel />
        </div>
        <div className="flex flex-col gap-6">
          <Controls
            videos={videos}
            selected={selected}
            onSelect={setSelected}
            onRefresh={() =>
              fetchVideos().then((data) => {
                setVideos(data);
                if (!selected && data.length > 0) {
                  setSelected(data[0].id);
                }
              })
            }
            objects={objects}
            tracking={tracking}
            frameSkip={frameSkip}
            setObjects={setObjects}
            setTracking={setTracking}
            setFrameSkip={setFrameSkip}
          />
          <TrafficDensity stats={stats} />
          <StatsPanel stats={stats} />
        </div>
      </div>
    </div>
  );
}
