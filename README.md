# Vision Engine

Realtime vehicle and road-object detection for pre-recorded dashcam footage. Uses a pretrained YOLOv10 detector streamed over WebSockets to a minimal research-style UI with traffic density analysis.

## Conceptual overview

This system is a lightweight perception stack optimized for fast, explainable inference on prerecorded driving videos. It is built around a classic edge-to-UI workflow:

1. **Input ingestion**: MP4 clips are selected or uploaded and resolved on the backend.
2. **Frame sampling**: Frames are read sequentially with optional frame skipping for throughput.
3. **Detection**: A pretrained YOLOv10 model runs single-pass object detection per frame.
4. **Annotation**: Bounding boxes and labels are drawn with safety-oriented color rules.
5. **Streaming**: Annotated frames are JPEG-encoded and streamed over WebSockets.
6. **UI analytics**: The frontend aggregates counts and computes traffic density heuristics.

## Model overview (YOLOv10)

YOLO (You Only Look Once) models are **one-stage detectors**: they predict bounding boxes and class probabilities in a single forward pass. YOLOv10 follows the modern YOLO design pattern optimized for efficiency:

- **Backbone**: Extracts multi-scale visual features from the input frame.
- **Neck**: Fuses features across scales to help detect small and large objects.
- **Head**: Predicts class probabilities and bounding boxes at multiple scales.

The model produces candidate detections that are filtered by confidence and then merged with **Non-Maximum Suppression (NMS)** to remove overlapping duplicates. This architecture emphasizes speed and stable throughput, which is why it is widely used for real-time applications.

## Training data and classes

The pretrained YOLOv10 weights are trained on the **COCO dataset** (80 classes). In this application, we focus on dashcam-relevant classes including:

- Person
- Car
- Truck
- Traffic light
- Stop sign
- Animals (bird, cat, dog, horse, sheep, cow, elephant, bear, zebra, giraffe)

The model is not retrained in this project; all detections come directly from pretrained weights.

## Inference workflow details

The backend pipeline processes each frame as follows:

1. **Read frame** from the input video.
2. **Optional skip** of additional frames to maintain target FPS.
3. **Run YOLO** on the current frame.
4. **Draw annotations** with color logic (see below).
5. **Compute stats** for the UI (object counts + FPS).
6. **Encode to JPEG** and stream over the WebSocket.

This is implemented in a single asynchronous loop that offloads inference to a worker thread to keep streaming responsive.

## Annotation logic

- **People are yellow** by default.
- **Close objects are red**, regardless of class, to emphasize proximity risk.
- All other objects use the default detection color.

“Close” is a simple geometric heuristic based on bounding box area and vertical position in the frame. This is intentionally lightweight and does not attempt full 3D distance estimation.

## Traffic density analysis

Traffic density is computed on the frontend using the counts returned from the backend. The logic is intentionally simple and explainable:

- **Vehicles** = car + truck
- **Pedestrians** = person
- **Total** = sum of all counted classes

Density thresholds:

- **Low**: 0–3 objects (vehicles + pedestrians)
- **Medium**: 4–8 objects
- **High**: 9+ objects

This is a heuristic for UI feedback and can be tuned easily if you want a more aggressive or conservative classification.

## Structure

- frontend: Next.js + Tailwind UI
- backend: FastAPI streaming + AI pipeline
- models: pretrained weights (optional local cache)
- services: AI pipeline modules
- utils: shared helpers

## Requirements

- Node.js 18+
- Python 3.10+

## Backend setup

```bash
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Notes:
- Place sample MP4 files in backend/videos
- Uploads go to backend/uploads
- YOLO weights are auto-downloaded unless models/yolov10n.pt is present
- Tracking uses ByteTrack via Ultralytics (no extra dependency)
- Generates report of the video

## Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000

## Usage

- Select a sample video or upload your own MP4.
- Toggle object detection and tracking.
- Adjust frame skip to trade fidelity for FPS.

## Optimization notes

- Frame skipping is handled server-side with `skip` query param.
- The pipeline uses async streaming and offloads inference to a worker thread.
- Use a GPU if available; the backend will automatically pick it through PyTorch.

## Configuration

Frontend environment variables (optional):
- NEXT_PUBLIC_API_URL (default http://localhost:8000)
- NEXT_PUBLIC_WS_URL (default ws://localhost:8000/ws/stream)

Backend environment variables (optional):
- GEMINI_API_KEY (required for report generation)
- GEMINI_MODEL (default gemini-1.5-flash)
