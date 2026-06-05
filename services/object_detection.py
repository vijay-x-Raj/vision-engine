from ultralytics import YOLO


ANIMAL_LABELS = {
    "bird",
    "cat",
    "dog",
    "horse",
    "sheep",
    "cow",
    "elephant",
    "bear",
    "zebra",
    "giraffe",
}

ALLOWED_LABELS = {
    "person",
    "car",
    "truck",
    "traffic light",
    "stop sign",
} | ANIMAL_LABELS


class ObjectDetector:
    def __init__(self, model_path, device=None, conf=0.35, imgsz=640):
        self.model = YOLO(model_path)
        if device:
            self.model.to(device)
        self.conf = conf
        self.imgsz = imgsz
        self.names = self.model.names

    def detect(self, frame, track=False):
        if track:
            results = self.model.track(
                frame,
                persist=True,
                tracker="bytetrack.yaml",
                verbose=False,
                conf=self.conf,
                imgsz=self.imgsz,
            )[0]
        else:
            results = self.model(
                frame,
                verbose=False,
                conf=self.conf,
                imgsz=self.imgsz,
            )[0]
        boxes = []
        if results.boxes is None:
            return boxes
        for box in results.boxes:
            xyxy = box.xyxy[0].tolist()
            cls_id = int(box.cls[0].item())
            conf = float(box.conf[0].item())
            label = self.names.get(cls_id, str(cls_id))
            if str(label).lower() not in ALLOWED_LABELS:
                continue
            track_id = None
            track_attr = getattr(box, "id", None)
            if track and track_attr is not None:
                try:
                    track_id = int(track_attr[0].item())
                except Exception:
                    track_id = None
            boxes.append(
                {
                    "xyxy": xyxy,
                    "cls_id": cls_id,
                    "conf": conf,
                    "label": label,
                    "track_id": track_id,
                }
            )
        return boxes
