"""Bounded, non-blocking hand-off between capture, inference and the UI."""
from collections import deque
from dataclasses import dataclass, replace
from queue import SimpleQueue
from threading import Condition, Event, Thread
from time import perf_counter

import cv2
from .tracking import Tracker


class Latest:
    def __init__(self):
        self.lock = Condition()
        self.item = None
        self.skipped = 0

    def put(self, item):
        with self.lock:
            self.skipped += int(self.item is not None)
            self.item = item
            self.lock.notify()

    def pop(self, timeout=0):
        with self.lock:
            if self.item is None and timeout:
                self.lock.wait(timeout)
            item, self.item = self.item, None
            return item


class Rate:
    def __init__(self):
        self.times = deque(maxlen=60)

    def tick(self, now):
        self.times.append(now)
        while len(self.times) > 2 and self.times[0] < now - 1.5:
            self.times.popleft()
        span = now - self.times[0]
        return (len(self.times) - 1) / span if span > 0.15 else None


@dataclass
class Result:
    frame: object
    hands: list
    stamp: float
    capture_rate: float | None
    inference_rate: float | None
    latency: float
    device: str
    skipped: int


def preview_frame(tracker, frame, stamp):
    """Preserve physical handedness, then mirror the pixels and cursor together."""
    # MediaPipe Tasks 1.5 labels the subject in an unmirrored camera frame.
    hands = tracker.detect(frame, stamp)
    mirrored = []
    for hand in hands:
        points = hand.points.copy()
        points[:, 0] = 1.0 - points[:, 0]
        mirrored.append(replace(hand, points=points))
    return cv2.flip(frame, 1), mirrored


def open_device(settings, cancel):
    indices = range(8) if settings.camera < 0 else [settings.camera]
    for idx in indices:
        for api in (cv2.CAP_DSHOW, cv2.CAP_MSMF):
            if cancel.is_set():
                return None
            cap = cv2.VideoCapture()
            ready = False
            try:
                if not cap.open(idx, api):
                    continue
                w, h = map(int, settings.resolution.split("x"))
                for prop, value in ((cv2.CAP_PROP_FRAME_WIDTH, w), (cv2.CAP_PROP_FRAME_HEIGHT, h),
                                    (cv2.CAP_PROP_FPS, settings.fps), (cv2.CAP_PROP_BUFFERSIZE, 1)):
                    if cancel.is_set():
                        return None
                    cap.set(prop, value)
                for _ in range(3):
                    if cancel.is_set():
                        return None
                    ok, frame = cap.read()
                    if ok and frame is not None:
                        name = f"Camera {idx}  ·  {cap.getBackendName()}"
                        ready = True
                        return cap, name, frame
            except cv2.error:
                continue
            finally:
                if not ready:
                    cap.release()
    raise RuntimeError("No usable camera. Check Windows camera access and close other camera apps.")


class Pipeline:
    def __init__(self, settings):
        self.settings = settings
        self.cancel = Event()
        self.raw, self.output = Latest(), Latest()
        self.errors = SimpleQueue()
        self.workers = [Thread(target=self._run, args=(fn,), daemon=True, name=fn.__name__)
                        for fn in (self.capture, self.infer)]

    def start(self):
        for worker in self.workers:
            worker.start()

    def stop(self):
        self.cancel.set()
        self.raw.pop()
        self.output.pop()

    def _run(self, fn):
        try:
            fn()
        except Exception as exc:
            if not self.cancel.is_set():
                self.errors.put(f"{fn.__name__.title()} failed. {exc}")
                self.cancel.set()

    def capture(self):
        opened = open_device(self.settings, self.cancel)
        if opened is None:
            return
        cap, device, frame = opened
        rate = Rate()
        try:
            while not self.cancel.is_set():
                stamp = perf_counter()
                self.raw.put((frame, stamp, rate.tick(stamp), device))
                ok, frame = cap.read()
                if not ok or frame is None:
                    raise RuntimeError("Camera disconnected or read failed.")
        finally:
            cap.release()

    def infer(self):
        if self.cancel.is_set():
            return
        tracker = Tracker(self.settings.confidence, self.settings.performance)
        rate = Rate()
        try:
            while not self.cancel.is_set():
                data = self.raw.pop(.10)
                if data is None:
                    continue
                frame, stamp, hz, device = data
                if perf_counter() - stamp > .20:
                    continue
                mirrored, hands = preview_frame(tracker, frame, stamp)
                done = perf_counter()
                if not self.cancel.is_set():
                    self.output.put(Result(mirrored, hands, stamp, hz, rate.tick(done),
                                           (done - stamp) * 1000, device, self.raw.skipped))
        finally:
            tracker.close()
