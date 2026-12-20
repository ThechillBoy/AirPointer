"""Time real local model inference. Does not open a camera or send input."""
import argparse
from pathlib import Path
import sys
from time import perf_counter

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from airpointer.tracking import Tracker, model_check

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("images", nargs="*", type=Path)
    parser.add_argument("--frames", type=int, default=60)
    args = parser.parse_args()
    if args.frames < 1:
        parser.error("Use a positive frame count.")
    print("Black 640x480 image", model_check(args.frames))
    for path in args.images:
        frame = cv2.imread(str(path))
        if frame is None:
            parser.error(f"Cannot read {path}")
        tracker = Tracker()
        try:
            timings, counts = [], []
            for i in range(args.frames + 3):
                start = perf_counter()
                hands = tracker.detect(frame, start)
                ms = (perf_counter() - start) * 1000
                if i >= 3:
                    timings.append(ms)
                    counts.append(len(hands))
            print(path.name, frame.shape, "hands", min(counts), "to", max(counts),
                  "median/p95 (ms)", np.round(np.percentile(timings, (50, 95)), 2))
        finally:
            tracker.close()
