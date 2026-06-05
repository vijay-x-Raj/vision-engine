import time
from collections import deque


class FPSMeter:
    def __init__(self, window=30):
        self.window = window
        self.times = deque(maxlen=window)
        self.last = None

    def tick(self):
        now = time.perf_counter()
        if self.last is None:
            self.last = now
            return 0.0
        self.times.append(now - self.last)
        self.last = now
        if not self.times:
            return 0.0
        avg = sum(self.times) / len(self.times)
        if avg <= 0:
            return 0.0
        return 1.0 / avg
