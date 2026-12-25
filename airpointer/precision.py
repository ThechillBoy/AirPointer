"""Map normalized camera positions into inclusive physical-pixel bounds."""
from dataclasses import dataclass
from math import dist, pi, sqrt


@dataclass(frozen=True)
class Display:
    x: int
    y: int
    w: int
    h: int

    def clamp(self, x, y):
        return (min(max(x, self.x), self.x + self.w - 1),
                min(max(y, self.y), self.y + self.h - 1))


def bounds(screens):
    x = min(s.x for s in screens)
    y = min(s.y for s in screens)
    return Display(x, y, max(s.x + s.w for s in screens) - x,
                   max(s.y + s.h for s in screens) - y)


def on_screen(point, screens):
    return min((s.clamp(*point) for s in screens), key=lambda xy: dist(point, xy))


def map_point(point, area, screen, gain):
    left, top, right, bottom = area
    # Center-weighted gain keeps the edges reachable below 1x.
    def axis(v, start, end, length):
        u = min(1., max(-1., 2 * (v - start) / (end - start) - 1))
        u *= gain + (1 - gain) * abs(u) if gain < 1 else gain
        return (u + 1) * .5 * (length - 1)
    return screen.clamp(screen.x + axis(point[0], left, right, screen.w),
                        screen.y + axis(point[1], top, bottom, screen.h))


class OneEuro:
    """Derivative-adaptive first-order low-pass filter in physical pixels."""
    def __init__(self):
        self.time = None

    def filter(self, raw, now, smoothing):
        if self.time is None or now - self.time > .18 or not smoothing:
            self.pos = raw
            self.velocity = (0., 0.)
        else:
            dt = max(.001, now - self.time)

            def blend(prev, sample, hz):
                alpha = 1 / (1 + 1 / (2 * pi * hz * dt))
                return tuple(a + alpha * (b - a) for a, b in zip(prev, sample))

            derivative = tuple((p - q) / dt for p, q in zip(raw, self.raw))
            self.velocity = blend(self.velocity, derivative, 2.)
            speed = dist(self.velocity, (0, 0))
            cutoff = 1.1 + 10 * (1 - smoothing) ** 2 + speed * (.012 - .008 * smoothing)
            self.pos = blend(self.pos, raw, cutoff)
        self.time, self.raw = now, raw
        return self.pos


class Cursor:
    def __init__(self, settings, screens):
        self.settings = settings
        self.screens = screens
        self.screen = bounds(screens)
        self.reset()

    def reset(self, *, keep_position=False):
        self.filter = OneEuro()
        if not keep_position:
            self.last = None

    def drag_origin(self):
        """Invert map_point at the last pixel sent, including smoothing and screen clamping."""
        screen, gain = self.screen, self.settings.sensitivity
        left, top, right, bottom = self.settings.area

        def axis(pixel, length, start, end):
            u = 2 * pixel / max(1, length - 1) - 1
            if gain < 1:
                # Solve |u| = gain * t + (1 - gain) * t² for the absolute displacement t.
                u = 2 * u / (gain + sqrt(gain * gain + 4 * (1 - gain) * abs(u)))
            else:
                u /= gain
            return start + (u + 1) * .5 * (end - start)

        x, y = self.last
        return axis(x - screen.x, screen.w, left, right), axis(y - screen.y, screen.h, top, bottom)

    def update(self, point, now):
        cfg = self.settings
        raw = map_point(point, cfg.area, self.screen, cfg.sensitivity)
        pos = self.filter.filter(raw, now, cfg.smoothing)
        pixel = on_screen(tuple(round(v) for v in pos), self.screens)
        if self.last is not None and dist(pixel, self.last) <= cfg.dead_zone:
            # Allow the last step onto an edge only if the next pixel is off all displays.
            for axis, (current, previous) in enumerate(zip(pixel, self.last)):
                if current == previous:
                    continue
                neighbor = list(pixel)
                neighbor[axis] += 1 if current > previous else -1
                if on_screen(neighbor, self.screens) != tuple(neighbor):
                    break
            else:
                return None
        self.last = pixel
        return pixel
