"""CPU video-mode tracker. This module never opens a capture device."""
from dataclasses import dataclass
import hashlib
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np

ASSETS = Path(__file__).resolve().parent.parent / "assets"
MODEL_HASH = "fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1"
EDGES = [(0, 5), (5, 9), (9, 13), (13, 17), (17, 0), (0, 1)] + [
    (i, i + 1) for i in range(1, 21) if i % 4
]


@dataclass(frozen=True)
class Hand:
    side: str
    score: float  # MediaPipe handedness score, not a landmark probability
    points: np.ndarray  # normalized xyz, 21 x 3
    aspect: float


class Tracker:
    def __init__(self, confidence=0.6, mode="Balanced"):
        import mediapipe as mp
        self.mp = mp
        model = (ASSETS / "hand_landmarker.task").read_bytes()
        if hashlib.sha256(model).hexdigest() != MODEL_HASH:
            raise ValueError("Hand model integrity check failed. Restore the original asset.")
        vision = mp.tasks.vision
        options = vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_buffer=model),
            running_mode=vision.RunningMode.VIDEO, num_hands=2,
            min_hand_detection_confidence=confidence,
            min_hand_presence_confidence=confidence,
            min_tracking_confidence=confidence,
        )
        self.detector = vision.HandLandmarker.create_from_options(options)
        self.width = {"Efficiency": 480, "Balanced": 720, "Detail": 1280}[mode]
        self.last_ms = -1

    def detect(self, camera_bgr, stamp):
        """Return unmirrored landmarks with the subject's physical hand label."""
        h, w = camera_bgr.shape[:2]
        src = camera_bgr
        if w > self.width:
            src = cv2.resize(src, (self.width, round(h * self.width / w)),
                             interpolation=cv2.INTER_AREA)
        rgb = cv2.cvtColor(src, cv2.COLOR_BGR2RGB)
        image = self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb)
        self.last_ms = max(self.last_ms + 1, int(stamp * 1000))
        result = self.detector.detect_for_video(image, self.last_ms)
        hands = []
        for categories, landmarks in zip(result.handedness, result.hand_landmarks):
            if not categories or len(landmarks) != 21:
                continue
            pts = np.array([(p.x, p.y, p.z) for p in landmarks], dtype=float)
            cat = categories[0]
            if np.isfinite(pts).all() and cat.category_name in ("Left", "Right"):
                hands.append(Hand(cat.category_name, cat.score, pts, w / h))
        return hands

    def close(self):
        self.detector.close()


def model_check(count=3):
    """No camera, no recorded data. Time the no-hand inference path only."""
    tracker = Tracker()
    try:
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        durations = []
        for i in range(count + 3):
            start = perf_counter()
            if tracker.detect(frame, start):
                raise RuntimeError("Unexpected detection on black image")
            if i >= 3:
                durations.append(1000 * (perf_counter() - start))
        return dict(median_ms=round(float(np.median(durations)), 2),
                    p95_ms=round(float(np.percentile(durations, 95)), 2),
                    no_hand_frames=count)
    finally:
        tracker.close()
