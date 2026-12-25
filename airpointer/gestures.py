"""Temporal arbitration for two hands. Returned actions have no side effects."""
from math import dist
from .config import BINDINGS, DISABLED, MOTIONS
from .precision import Cursor
from .recognition import recognize


class Machine:
    def __init__(self, settings, screens):
        self.cfg = settings
        self.cursor = Cursor(settings, screens)
        self.paused = False
        self.last_fire = -10.
        self.last_stamp = None
        self.last_palm = None
        self.reset()

    def reset(self):
        self.candidate = None
        self.since = 0.
        self.count = 0
        self.active = None
        self.dragging = False
        self.pinched = False
        self.ready = False
        self.cursor.reset()
        self.last_palm = None
        self.last_other = None
        self.label = "Waiting for hand"
        self.action = ""
        self.ratio = None

    def lost(self):
        events = [("up", None)] if self.dragging else []
        self.reset()
        if self.paused:
            self.label = "Paused by fist"
        return events

    def process(self, hands, now):
        # Ambiguous ownership never transfers an active drag to another hand.
        main = [h for h in hands if h.side == self.cfg.dominant]
        if len(main) != 1 or main[0].score < .55:
            return self.lost()
        held = self.candidate if self.candidate in ("index", "middle") else None
        pose = recognize(main[0], self.cfg.pinch, held)
        if pose.name == "invalid" or (self.last_palm and dist(pose.palm, self.last_palm) > .28):
            return self.lost()
        self.last_palm = pose.palm
        extra = None
        if self.cfg.secondary and pose.name == "palm" and not self.paused:
            other = [h for h in hands if h.side != self.cfg.dominant and h.score >= .60]
            if len(other) == 1:
                hold = (self.candidate or "").removeprefix("alt_")
                extra = recognize(other[0], self.cfg.pinch, hold if self.candidate
                                  and self.candidate.startswith("alt_") else None)
        return self.step(pose, extra, now)

    def step(self, pose, other, now):
        if self.last_stamp is not None and now - self.last_stamp > .22:
            self.last_stamp = now
            return self.lost()
        self.last_stamp = now
        name = pose.name
        self.ratio = pose.index_gap
        if other and self.last_other and dist(other.palm, self.last_other) > .28:
            other = None
        self.last_other = other.palm if other else None
        if (not self.paused and name == "palm" and self.cfg.secondary and other
                and "alt_" + other.name in BINDINGS):
            pose = other
            name = "alt_" + other.name
        out = []
        if name != self.candidate:
            # Opening fingers can change pose before the release is confirmed.
            if self.pinched and self.candidate == self.active:
                self.release_start = now
            if self.active and (self.active.startswith("alt_") or self.action in MOTIONS):
                self.active = None
            self.candidate, self.since, self.count = name, now, 1
        else:
            self.count += 1
        age = now - self.since
        delay = .14 if name in ("fist", "palm") else (.035 if name == "point" else .075)
        if self.active != name:
            if self.dragging:
                self.dragging = False
                self.pinched = False
                self.active = None
                self.ready = False
                self.cursor.reset(keep_position=True)
                return [("up", None)]
            # Click only after a clear release, never on loss or a competing pinch.
            if self.pinched:
                gap = pose.index_gap if self.active == "index" else pose.middle_gap
                if (name in ("index", "middle", "fist") or name.startswith("alt_")
                        or gap <= self.cfg.pinch + .12):
                    self.pinched = False
                    self.active = None
                    self.ready = False
                elif now - self.release_start >= .035:
                    if (self.release_start - self.press_time < self.cfg.hold_ms / 1000
                            and dist(self.anchor, pose.palm) < .09):
                        out = self.fire(self.cfg.bindings[self.active], now)
                    self.active = None
                    self.pinched = False
                    self.ready = name in ("point", "neutral", "palm") and age >= delay
                    return out
                else:
                    return []
            if age < delay or self.count < 2:
                return []
            self.active = name
            self.origin = pose.palm
            self.consumed = False
            self.label = BINDINGS.get(name, ("Resting",))[0]
            if name.startswith("alt_"):
                self.label = "Secondary · " + self.label
            self.action = self.cfg.bindings.get(name, "")
            if name == "fist" and self.action == "Pause":
                self.paused = True
                self.ready = False
                self.cursor.reset()
            if name == "palm" and self.action == "Resume":
                self.paused = False
            if self.paused:
                self.label, self.action = "Paused by fist", "Show an open palm"
                return []
            if name in ("point", "palm", "neutral"):
                self.ready = True
            if name in ("index", "middle"):
                if self.ready:
                    self.pinched = True
                    self.press_time = self.since
                    self.anchor = pose.palm
                    self.pinch_tip = pose.tip
                else:
                    self.action = "Open hand first"
                self.ready = False
            elif name == "alt_middle":
                if self.ready:
                    out = self.fire(self.action, now)
                self.ready = False
            elif name not in ("point", "neutral", "palm"):
                self.ready = False

        if self.paused:
            return []
        if name == "index" and self.pinched and age >= self.cfg.hold_ms / 1000:
            drag = self.cfg.bindings["hold"]
            self.action = drag
            self.label = "Hold index pinch"
            if drag != DISABLED:
                if not self.dragging:
                    self.dragging = True
                    self.drag_base = self.cursor.drag_origin() if self.cursor.last else self.pinch_tip
                    out.append(("down", drag.split()[0]))
                coords = zip(self.drag_base, pose.tip, self.pinch_tip)
                target = tuple(base + (tip - start) for base, tip, start in coords)
                self.move(target, now, out)
        elif self.action == "Move cursor":
            self.move(pose.tip, now, out)
        elif self.action in MOTIONS:
            out.extend(self.motion(pose.palm, now))
        return out

    def move(self, point, now, out):
        xy = self.cursor.update(point, now)
        if xy is not None:
            out.append(("move", xy))

    def fire(self, action, now):
        if now - self.last_fire < self.cfg.cooldown / 1000 or action == DISABLED:
            return []
        self.last_fire = now
        if action == "Play / pause":
            return [("media", "play")]
        if action == "Switch app":
            return [("switch", None)]
        return [("click", action.split()[0])]

    def motion(self, palm, now):
        dx, dy = palm[0] - self.origin[0], self.origin[1] - palm[1]
        if self.action == "Switch by swipe":
            if abs(dx) > .15 and not self.consumed:
                self.consumed = True
                return self.fire("Switch app", now)
        elif self.action == "Volume":
            if abs(dy) >= .035 and now - self.last_fire >= .095:
                self.origin, self.last_fire = palm, now
                return [("media", "up" if dy > 0 else "down")]
        else:
            horizontal = self.action == "Horizontal scroll"
            delta = dx if horizontal else dy
            step = .042 / self.cfg.scroll
            ticks = min(4, max(-4, int(delta / step)))
            if ticks:
                self.origin = palm
                return [("horizontal" if horizontal else "vertical", 120 * ticks)]
        return []
