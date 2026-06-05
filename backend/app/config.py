from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
SAMPLE_DIR = BACKEND_DIR / "videos"
UPLOAD_DIR = BACKEND_DIR / "uploads"
MODEL_DIR = ROOT_DIR / "models"
OUTPUT_DIR = BACKEND_DIR / "outputs"
VEHICLE_DB = OUTPUT_DIR / "vehicles.db"
VEHICLE_FRAMES_DIR = OUTPUT_DIR / "vehicles"

DEFAULT_MODEL = "yolov10n.pt"
ALLOWED_VIDEO_EXT = {".mp4", ".mov", ".mkv", ".avi"}
