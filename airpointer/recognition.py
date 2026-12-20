"""Geometry only. No timers, actions or desktop state."""
from dataclasses import dataclass
from math import dist


@dataclass(frozen=True)
class Pose:
    name: str
    tip: tuple
    palm: tuple
    index_gap: float
    middle_gap: float


def recognize(hand, threshold, held=None):
    xy = hand.points[:, :2] * (hand.aspect, 1.)
    def d(i, j):
        return dist(xy[i], xy[j])

    size = max(d(0, 9), d(5, 17), .0001)
    tip = tuple(hand.points[8, :2])
    palm = tuple(hand.points[9, :2])
    a, b = d(4, 8) / size, d(4, 12) / size
    extended = [d(i, 0) > 1.13 * d(i - 2, 0) for i in (8, 12, 16, 20)]
    # A folded middle finger can touch the thumb during ordinary pointing.
    index_ok = d(8, 0) > .98 * size and d(8, 5) > .32 * size
    middle_ok = d(12, 0) > .98 * size and d(12, 9) > .32 * size
    name = "neutral"
    if size < .045:
        name = "invalid"
    elif not any(extended) and all(d(0, i) < 1.08 * size for i in (8, 12, 16, 20)):
        # A fist can put thumb and index tips close together even during a drag.
        name = "fist"
    elif held == "index" and a <= threshold + .12:
        name = "index"
    elif held == "middle" and b <= threshold + .12:
        name = "middle"
    elif index_ok and a <= threshold and (not middle_ok or a + .035 < b):
        name = "index"
    elif middle_ok and b <= threshold and (not index_ok or b + .035 < a):
        name = "middle"
    elif all(extended) and d(4, 5) > .36 * size:
        name = "palm"
    elif extended == [True, True, False, False]:
        name = "two"
    elif extended == [True, False, False, False]:
        name = "point"
    return Pose(name, tip, palm, a, b)
