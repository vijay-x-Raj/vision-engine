from pathlib import Path

from app.config import ALLOWED_VIDEO_EXT, SAMPLE_DIR, UPLOAD_DIR


def _is_video(path):
    return path.suffix.lower() in ALLOWED_VIDEO_EXT


def list_videos():
    videos = []
    for source, base in ("samples", SAMPLE_DIR), ("uploads", UPLOAD_DIR):
        if not base.exists():
            continue
        for item in sorted(base.iterdir()):
            if item.is_file() and _is_video(item):
                videos.append(
                    {
                        "id": f"{source}/{item.name}",
                        "name": item.name,
                        "source": source,
                    }
                )
    return videos


def resolve_video_path(video_id):
    if not video_id or "/" not in video_id:
        return None
    source, name = video_id.split("/", 1)
    if source == "samples":
        path = SAMPLE_DIR / name
    elif source == "uploads":
        path = UPLOAD_DIR / name
    else:
        return None
    if path.exists() and _is_video(path):
        return path
    return None
