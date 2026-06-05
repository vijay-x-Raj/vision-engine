import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
for path in (str(ROOT_DIR), str(BACKEND_DIR)):
    if path not in sys.path:
        sys.path.append(path)

from fastapi import FastAPI, File, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware

from app.config import SAMPLE_DIR, UPLOAD_DIR
from services.ai_pipeline import VideoPipeline
from services.reporting import generate_report
from utils.video_io import list_videos, resolve_video_path

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)




@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/videos")
def videos():
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    return {"videos": list_videos()}


@app.get("/api/report")
def report():
    stats, text = generate_report()
    return {"stats": stats, "report": text}


@app.get("/api/report/download")
def report_download():
    stats, text = generate_report()
    filename = f"report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.txt"
    return Response(
        content=text,
        media_type="text/plain",
        headers={"Content-Disposition": f"attachment; filename=\"{filename}\""},
    )


@app.post("/api/upload")
async def upload_video(file: UploadFile = File(...)):
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    filename = Path(file.filename).name
    if not filename:
        return {"error": "invalid file"}
    dest = UPLOAD_DIR / filename
    with dest.open("wb") as f:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            f.write(chunk)
    return {"id": f"uploads/{filename}", "name": filename}


@app.websocket("/ws/stream")
async def stream(websocket: WebSocket):
    await websocket.accept()
    params = websocket.query_params
    video_id = params.get("video")
    enable_objects = params.get("objects", "1") == "1"
    enable_tracking = params.get("tracking", "0") == "1"
    frame_skip = int(params.get("skip", "0"))
    target_fps = int(params.get("fps", "30"))

    video_path = resolve_video_path(video_id)
    if video_path is None:
        await websocket.send_text(json.dumps({"type": "error", "message": "video not found"}))
        await websocket.close()
        return

    pipeline = VideoPipeline(
        video_path,
        enable_objects=enable_objects,
        frame_skip=frame_skip,
        target_fps=target_fps,
        enable_tracking=enable_tracking,
    )

    stats_counter = 0
    try:
        while True:
            frame_bytes, stats, delay = await asyncio.to_thread(
                pipeline.read_processed_frame
            )
            if frame_bytes is None:
                break
            if stats_counter % 5 == 0:
                await websocket.send_text(json.dumps({"type": "stats", **stats}))
            stats_counter += 1
            await websocket.send_bytes(frame_bytes)
            if delay > 0:
                await asyncio.sleep(delay)
    except WebSocketDisconnect:
        pass
    finally:
        pipeline.close()
