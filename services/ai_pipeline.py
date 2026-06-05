import time

import cv2

from app.config import DEFAULT_MODEL, MODEL_DIR, VEHICLE_DB, VEHICLE_FRAMES_DIR
from services.object_detection import ObjectDetector
from services.vehicle_dataset import VehicleDatasetLogger, clear_dataset_outputs
from utils.perf import FPSMeter


class VideoPipeline:
    def __init__(
        self,
        video_path,
        enable_objects=True,
        frame_skip=0,
        target_fps=30,
        enable_tracking=False,
        device=None,
    ):
        self.video_path = str(video_path)
        self.enable_objects = enable_objects
        self.frame_skip = max(int(frame_skip), 0)
        self.target_fps = max(int(target_fps), 1)
        self.enable_tracking = enable_tracking
        self.device = device
        self.cap = cv2.VideoCapture(self.video_path)
        self.fps_meter = FPSMeter()
        self.last_emit = time.perf_counter()
        self.frame_index = 0

        clear_dataset_outputs(VEHICLE_DB, VEHICLE_FRAMES_DIR)
        model_path = MODEL_DIR / DEFAULT_MODEL
        self.detector = ObjectDetector(str(model_path), device=device)
        self.dataset_logger = VehicleDatasetLogger(
            VEHICLE_DB,
            VEHICLE_FRAMES_DIR,
        )

    def close(self):
        if self.cap:
            self.cap.release()
        if self.dataset_logger:
            self.dataset_logger.close()

    def _draw_label(self, frame, text, x, y, bg_color, text_color=(255, 255, 255)):
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.65
        thickness = 2
        pad = 4
        (text_w, text_h), baseline = cv2.getTextSize(text, font, font_scale, thickness)
        frame_h, frame_w = frame.shape[:2]

        x = int(max(0, min(x, frame_w - 1)))
        y_text = int(y) - 8
        if y_text - text_h - pad < 0:
            y_text = int(y) + text_h + pad + 6

        left = x
        right = min(frame_w - 1, x + text_w + pad * 2)
        if right - left < text_w + pad * 2:
            left = max(0, frame_w - text_w - pad * 2)
            right = left + text_w + pad * 2

        top = max(0, y_text - text_h - pad)
        bottom = min(frame_h - 1, y_text + pad + baseline)

        cv2.rectangle(frame, (left, top), (right, bottom), bg_color, -1)
        cv2.putText(
            frame,
            text,
            (left + pad, y_text),
            font,
            font_scale,
            text_color,
            thickness,
            cv2.LINE_AA,
        )

    def _is_ego_vehicle(self, label_key, x1, y1, x2, y2, frame_w, frame_h):
        if label_key not in ("car", "truck", "vehicle"):
            return False
        box_w = max(1, x2 - x1)
        box_h = max(1, y2 - y1)
        near_bottom = y2 >= int(0.92 * frame_h)
        wide = box_w >= int(0.6 * frame_w)
        low = y1 >= int(0.45 * frame_h)
        short = box_h <= int(0.55 * frame_h)
        # Heuristic: large, low, bottom-anchored vehicle is likely the dashcam car.
        return near_bottom and wide and low and short

    def _draw_detections(self, frame, detections):
        counts = {}
        height, width = frame.shape[:2]
        for det in detections:
            x1, y1, x2, y2 = [int(v) for v in det["xyxy"]]
            label = det["label"]
            label_key = str(label).lower()
            track_id = det.get("track_id")
            counts[label] = counts.get(label, 0) + 1
            box_w = max(1, x2 - x1)
            box_h = max(1, y2 - y1)
            area_ratio = (box_w * box_h) / float(width * height)
            is_ego = self._is_ego_vehicle(label_key, x1, y1, x2, y2, width, height)
            is_close = (
                (area_ratio >= 0.08 or (y2 >= int(0.9 * height) and box_h >= int(0.25 * height)))
                and not is_ego
            )

            if is_close:
                color = (0, 0, 255)
            elif label_key in ("person", "pedestrian"):
                color = (0, 255, 255)
            else:
                color = (0, 220, 120)
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            if track_id is not None:
                text = f"{label} {det['conf']:.2f} ID {track_id}"
            else:
                text = f"{label} {det['conf']:.2f}"
            self._draw_label(frame, text, x1, y1, (0, 0, 0))
        return counts

    def read_processed_frame(self):
        if not self.cap or not self.cap.isOpened():
            return None, None

        ret, frame = self.cap.read()
        if not ret:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ret, frame = self.cap.read()
            if not ret:
                return None, None

        for _ in range(self.frame_skip):
            self.cap.grab()

        stats = {
            "counts": {},
            "fps": 0.0,
        }

        detections = []
        if self.enable_objects and self.detector:
            detections = self.detector.detect(frame, track=self.enable_tracking)
            stats["counts"] = self._draw_detections(frame, detections)

        timestamp_ms = self.cap.get(cv2.CAP_PROP_POS_MSEC)
        for det in detections:
            label_key = str(det["label"]).lower()
            if label_key in ("car", "truck"):
                self.dataset_logger.log_vehicle(
                    frame,
                    det["xyxy"],
                    det["label"],
                    det.get("track_id"),
                    self.frame_index,
                    timestamp_ms,
                )
            elif label_key in ("person", "pedestrian"):
                self.dataset_logger.log_pedestrian(
                    det["xyxy"],
                    det.get("track_id"),
                    self.frame_index,
                    timestamp_ms,
                )


        stats["session"] = self.dataset_logger.get_session_stats()
        stats["fps"] = self.fps_meter.tick()
        self.frame_index += 1
        cv2.putText(
            frame,
            f"FPS {stats['fps']:.1f}",
            (14, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )

        encoded = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 85])[1]
        frame_bytes = encoded.tobytes()

        now = time.perf_counter()
        delay = max(0.0, (1.0 / self.target_fps) - (now - self.last_emit))
        self.last_emit = now + delay
        return frame_bytes, stats, delay
