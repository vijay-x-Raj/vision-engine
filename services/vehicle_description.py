import cv2
import numpy as np


COLOR_BUCKETS = [
    ("black", (0, 0, 0), (180, 255, 50)),
    ("white", (0, 0, 200), (180, 35, 255)),
    ("gray", (0, 0, 60), (180, 30, 200)),
    ("red", (0, 120, 70), (10, 255, 255)),
    ("red", (170, 120, 70), (180, 255, 255)),
    ("orange", (10, 120, 70), (20, 255, 255)),
    ("yellow", (20, 120, 70), (35, 255, 255)),
    ("green", (35, 120, 70), (85, 255, 255)),
    ("blue", (85, 120, 70), (130, 255, 255)),
]


def dominant_color_name(image_bgr):
    if image_bgr is None or image_bgr.size == 0:
        return "unknown"
    hsv = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2HSV)
    counts = {}
    for name, lower, upper in COLOR_BUCKETS:
        mask = cv2.inRange(hsv, np.array(lower), np.array(upper))
        counts[name] = int(cv2.countNonZero(mask))
    if not counts:
        return "unknown"
    best = max(counts, key=counts.get)
    if counts[best] <= 0:
        return "unknown"
    return best


class VehicleDescriptor:
    def describe(self, frame, bbox, label):
        x1, y1, x2, y2 = [int(v) for v in bbox]
        roi = frame[max(0, y1):max(0, y2), max(0, x1):max(0, x2)]
        color = dominant_color_name(roi)
        label_key = str(label).lower()
        if label_key == "truck":
            vehicle_type = "truck"
        else:
            vehicle_type = "car"
        if color == "unknown":
            return vehicle_type.title()
        return f"{color.title()} {vehicle_type.title()}"
