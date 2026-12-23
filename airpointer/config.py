"""Configuration schema shared by the settings editor and JSON importer."""
import json
import os
import tempfile
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

DISABLED = "Disabled"
MIN_AREA_SPAN = .1499  # Allow for rounding at the 15% boundary.
TAPS = ("Left click", "Right click", "Play / pause", "Switch app")
MOTIONS = ("Vertical scroll", "Horizontal scroll", "Volume", "Switch by swipe")
BINDINGS = {
    "point": ("Index finger", ("Move cursor", *MOTIONS)),
    "index": ("Index pinch", TAPS),
    "middle": ("Middle pinch", ("Right click", "Left click", "Play / pause", "Switch app")),
    "hold": ("Hold index pinch", ("Left drag", "Right drag")),
    "two": ("Two fingers", MOTIONS),
    "fist": ("Closed fist", ("Pause",)),
    "palm": ("Open palm", ("Resume",)),
    "alt_index": ("Index pinch", ("Volume", *MOTIONS[:2], "Switch by swipe")),
    "alt_middle": ("Middle pinch", ("Play / pause", "Switch app")),
    "alt_point": ("Index finger", ("Switch by swipe", *MOTIONS[:3])),
    "alt_two": ("Two fingers", ("Horizontal scroll", "Vertical scroll", "Volume", "Switch by swipe")),
}
CHOICES = {
    "camera": tuple(range(-1, 16)), "resolution": ("640x480", "1280x720", "1920x1080"),
    "fps": (15, 24, 30, 60), "performance": ("Efficiency", "Balanced", "Detail"),
    "theme": ("Graphite", "Midnight", "High contrast"),
    "shortcut": tuple(m + "+" + k for m in ("Ctrl+Shift", "Ctrl+Alt", "Alt+Shift")
                      for k in ("F8", "F9", "F10", "F11", "Esc") if m + k != "Ctrl+ShiftEsc"),
    "dominant": ("Right", "Left"), "display": tuple(range(-1, 32)),
}
RANGES = {
    "confidence": (.3, .95), "sensitivity": (.5, 2.), "smoothing": (0., 1.),
    "dead_zone": (0, 24), "pinch": (.12, .55), "scroll": (.2, 3.),
    "cooldown": (100, 1000), "hold_ms": (250, 1000),
}


@dataclass
class Settings:
    camera: int = -1
    resolution: str = "640x480"
    fps: int = 30
    performance: str = "Balanced"
    theme: str = "Graphite"
    shortcut: str = "Ctrl+Shift+F8"
    dominant: str = "Right"
    secondary: bool = False
    display: int = 0
    area: tuple = (.12, .12, .88, .88)
    confidence: float = .60
    sensitivity: float = 1.
    smoothing: float = .65
    dead_zone: int = 4
    pinch: float = .32
    scroll: float = 1.
    cooldown: int = 320
    hold_ms: int = 450
    bindings: dict = field(default_factory=lambda: {k: v[1][0] for k, v in BINDINGS.items()})

    @classmethod
    def parse(cls, data):
        if not isinstance(data, dict) or data.keys() - {f.name for f in fields(cls)}:
            raise ValueError("Unknown or invalid settings")
        cfg = cls(**data)
        for name, values in CHOICES.items():
            v = getattr(cfg, name)
            if type(v) is not type(values[0]) or v not in values:
                raise ValueError(f"Unsupported {name}")
        for name, (lo, hi) in RANGES.items():
            v = getattr(cfg, name)
            if (type(v) not in (int, float) or not lo <= v <= hi
                    or (type(lo) is int and type(v) is not int)):
                raise ValueError(f"Invalid {name}")
        if type(cfg.secondary) is not bool:
            raise ValueError("Invalid secondary hand preference")
        if not isinstance(cfg.area, (list, tuple)) or len(cfg.area) != 4 or not all(
                type(x) in (int, float) and 0 <= x <= 1 for x in cfg.area):
            raise ValueError("Invalid tracking area")
        l, t, r, b = cfg.area
        if min(r - l, b - t) < MIN_AREA_SPAN:
            raise ValueError("Select at least 15% of the width and height")
        cfg.area = tuple(cfg.area)
        if not isinstance(cfg.bindings, dict) or cfg.bindings.keys() != BINDINGS.keys():
            raise ValueError("Incomplete bindings")
        for k, action in cfg.bindings.items():
            if action not in (*BINDINGS[k][1], DISABLED):
                raise ValueError(f"Invalid binding for {k}")
        if cfg.bindings["fist"] == "Pause" and cfg.bindings["palm"] != "Resume":
            raise ValueError("Fist pause requires open-palm resume")
        return cfg

    @classmethod
    def load(cls, path):
        if path.stat().st_size > 65536:
            raise ValueError("Settings file is too large")
        return cls.parse(json.loads(path.read_text(encoding="utf-8-sig")))

    def save(self, path):
        data = asdict(self)
        type(self).parse(data)
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8",
                                         delete=False) as tmp:
            json.dump(data, tmp, indent=2, allow_nan=False)
        try:
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def settings_path():
    return Path(os.environ["LOCALAPPDATA"]) / "AirPointer" / "settings.json"
