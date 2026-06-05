import sqlite3
import threading
from pathlib import Path
import shutil
from dataclasses import dataclass
from datetime import timedelta

import cv2

from services.vehicle_description import VehicleDescriptor


@dataclass
class VehicleEntry:
    entry_id: int
    track_id: int | None
    last_bbox: list[float]
    last_frame: int
    best_area: float
    image_path: str


@dataclass
class TrackEntry:
    track_id: int | None
    last_bbox: list[float]
    last_frame: int


class VehicleDatasetLogger:
    def __init__(
        self,
        db_path,
        output_dir,
        iou_threshold=0.5,
        max_gap=30,
        ped_iou_threshold=0.65,
        ped_min_hits=3,
        ped_hit_window=12,
    ):
        self.db_path = Path(db_path)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.vehicle_entries: list[VehicleEntry] = []
        self.ped_entries: list[TrackEntry] = []
        self.vehicle_total = 0
        self.ped_total = 0
        self.car_total = 0
        self.truck_total = 0
        self.first_ts_ms = None
        self.last_ts_ms = None
        self.iou_threshold = float(iou_threshold)
        self.max_gap = int(max_gap)
        self.ped_iou_threshold = float(ped_iou_threshold)
        self.ped_min_hits = int(ped_min_hits)
        self.ped_hit_window = int(ped_hit_window)
        self.ped_hits = {}
        self.descriptor = VehicleDescriptor()
        self.lock = threading.Lock()
        self._init_db()

    def _init_db(self):
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        with self.lock:
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS vehicles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT,
                    description TEXT,
                    gps TEXT,
                    vehicle_type TEXT
                )
                """
            )
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS pedestrians (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT,
                    gps TEXT
                )
                """
            )
            self.conn.commit()
            self._ensure_columns()

    def _ensure_columns(self):
        self._ensure_table_columns(
            "vehicles",
            {
                "timestamp": "TEXT",
                "description": "TEXT",
                "gps": "TEXT",
                "vehicle_type": "TEXT",
            },
        )
        self._ensure_table_columns(
            "pedestrians",
            {
                "timestamp": "TEXT",
                "gps": "TEXT",
            },
        )
        self.conn.commit()

    def _ensure_table_columns(self, table, columns):
        cursor = self.conn.execute(f"PRAGMA table_info({table})")
        existing = {row[1] for row in cursor.fetchall()}
        for name, col_type in columns.items():
            if name not in existing:
                self.conn.execute(
                    f"ALTER TABLE {table} ADD COLUMN {name} {col_type}"
                )

    def close(self):
        if self.conn:
            with self.lock:
                self.conn.commit()
                self.conn.close()

    def _format_timestamp(self, timestamp_ms):
        if timestamp_ms is None:
            return ""
        try:
            total_seconds = max(0.0, float(timestamp_ms) / 1000.0)
        except Exception:
            return ""
        delta = timedelta(seconds=total_seconds)
        minutes, seconds = divmod(delta.seconds, 60)
        hours, minutes = divmod(minutes, 60)
        millis = int((total_seconds - int(total_seconds)) * 1000)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{millis:03d}"

    def _record_timestamp(self, timestamp_ms):
        if timestamp_ms is None:
            return
        try:
            value = float(timestamp_ms)
        except Exception:
            return
        if self.first_ts_ms is None or value < self.first_ts_ms:
            self.first_ts_ms = value
        if self.last_ts_ms is None or value > self.last_ts_ms:
            self.last_ts_ms = value

    def _avg_per_min(self):
        total = self.vehicle_total + self.ped_total
        if total <= 0:
            return 0.0
        if self.first_ts_ms is not None and self.last_ts_ms is not None:
            span = max(0.0, (self.last_ts_ms - self.first_ts_ms) / 1000.0)
            minutes = max(span / 60.0, 1.0)
            return total / minutes
        return float(total)

    def get_session_stats(self):
        avg_per_min = self._avg_per_min()
        if avg_per_min <= 6:
            traffic = "Low"
        elif avg_per_min <= 12:
            traffic = "Medium"
        else:
            traffic = "High"
        return {
            "total_vehicles": self.vehicle_total,
            "total_pedestrians": self.ped_total,
            "total_cars": self.car_total,
            "total_trucks": self.truck_total,
            "avg_per_min": round(avg_per_min, 2),
            "avg_traffic": traffic,
        }

    def _iou(self, box_a, box_b):
        ax1, ay1, ax2, ay2 = box_a
        bx1, by1, bx2, by2 = box_b
        inter_x1 = max(ax1, bx1)
        inter_y1 = max(ay1, by1)
        inter_x2 = min(ax2, bx2)
        inter_y2 = min(ay2, by2)
        if inter_x2 <= inter_x1 or inter_y2 <= inter_y1:
            return 0.0
        inter_area = (inter_x2 - inter_x1) * (inter_y2 - inter_y1)
        area_a = max(1.0, (ax2 - ax1) * (ay2 - ay1))
        area_b = max(1.0, (bx2 - bx1) * (by2 - by1))
        return inter_area / float(area_a + area_b - inter_area)

    def _find_duplicate(self, entries, track_id, bbox, frame_index, iou_threshold=None):
        iou_threshold = self.iou_threshold if iou_threshold is None else iou_threshold
        if track_id is not None:
            for entry in entries:
                if entry.track_id == track_id:
                    return entry
        for entry in entries:
            if frame_index - entry.last_frame > self.max_gap:
                continue
            if self._iou(entry.last_bbox, bbox) >= iou_threshold:
                return entry
        return None

    def _ped_key(self, bbox, track_id):
        if track_id is not None:
            return f"track:{track_id}"
        x1, y1, x2, y2 = bbox
        cx = int((x1 + x2) / 2)
        cy = int((y1 + y2) / 2)
        return f"cell:{cx // 40}:{cy // 40}"

    def _save_crop(self, frame, bbox, entry_id):
        x1, y1, x2, y2 = [int(v) for v in bbox]
        crop = frame[max(0, y1):max(0, y2), max(0, x1):max(0, x2)]
        if crop.size == 0:
            return ""
        path = self.output_dir / f"vehicle_{entry_id}.jpg"
        cv2.imwrite(str(path), crop)
        return str(path)

    def log_vehicle(self, frame, bbox, label, track_id, frame_index, timestamp_ms):
        entry = self._find_duplicate(self.vehicle_entries, track_id, bbox, frame_index)
        area = max(1.0, (bbox[2] - bbox[0]) * (bbox[3] - bbox[1]))

        if entry:
            entry.last_bbox = bbox
            entry.last_frame = frame_index
            if track_id is not None and entry.track_id is None:
                entry.track_id = track_id
            if area > entry.best_area:
                entry.best_area = area
                entry.image_path = self._save_crop(frame, bbox, entry.entry_id)
            return False

        label_key = str(label).lower()
        vehicle_type = "truck" if "truck" in label_key else "car"
        description = self.descriptor.describe(frame, bbox, label)
        timestamp = self._format_timestamp(timestamp_ms)
        gps = ""
        with self.lock:
            cursor = self.conn.execute(
                "INSERT INTO vehicles (timestamp, description, gps, vehicle_type) VALUES (?, ?, ?, ?)",
                (timestamp, description, gps, vehicle_type),
            )
            self.conn.commit()
            entry_id = cursor.lastrowid
        self.vehicle_total += 1
        label_key = str(label).lower()
        if "truck" in label_key:
            self.truck_total += 1
        else:
            self.car_total += 1
        self._record_timestamp(timestamp_ms)
        image_path = self._save_crop(frame, bbox, entry_id)
        self.vehicle_entries.append(
            VehicleEntry(
                entry_id=entry_id,
                track_id=track_id,
                last_bbox=bbox,
                last_frame=frame_index,
                best_area=area,
                image_path=image_path,
            )
        )
        return True

    def log_pedestrian(self, bbox, track_id, frame_index, timestamp_ms):
        entry = self._find_duplicate(
            self.ped_entries,
            track_id,
            bbox,
            frame_index,
            iou_threshold=self.ped_iou_threshold,
        )
        if entry:
            entry.last_bbox = bbox
            entry.last_frame = frame_index
            if track_id is not None and entry.track_id is None:
                entry.track_id = track_id
            return False

        key = self._ped_key(bbox, track_id)
        record = self.ped_hits.get(key)
        if record is None or frame_index - record["last_frame"] > self.ped_hit_window:
            record = {"count": 0, "last_frame": frame_index}
        record["count"] += 1
        record["last_frame"] = frame_index
        self.ped_hits[key] = record

        if record["count"] < self.ped_min_hits:
            return False

        timestamp = self._format_timestamp(timestamp_ms)
        gps = ""
        with self.lock:
            self.conn.execute(
                "INSERT INTO pedestrians (timestamp, gps) VALUES (?, ?)",
                (timestamp, gps),
            )
            self.conn.commit()

        self.ped_total += 1
        self._record_timestamp(timestamp_ms)

        self.ped_entries.append(
            TrackEntry(
                track_id=track_id,
                last_bbox=bbox,
                last_frame=frame_index,
            )
        )
        return True


def clear_dataset_outputs(db_path, frames_dir):
    db_path = Path(db_path)
    frames_dir = Path(frames_dir)
    if db_path.exists():
        db_path.unlink(missing_ok=True)
    if frames_dir.exists():
        for item in frames_dir.iterdir():
            if item.is_file():
                item.unlink(missing_ok=True)
            elif item.is_dir():
                shutil.rmtree(item, ignore_errors=True)
