"""Offline packaging and UI checks. Never open a camera or enable input."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep
import traceback

from .app import Window
from .guard import Watchdog
from .tracking import model_check


def run(app, args):
    report = {}
    try:
        with TemporaryDirectory() as tmp:
            window = Window(Path(tmp) / "settings.json")
            window.show()
            for n in range(5):
                window.navigate(n, False)
                app.processEvents()
                assert window.stack.currentIndex() == n and not window.armed
                assert window.pipe is None
            window.close()
            report["pages"] = 5
        guard = Watchdog()
        try:
            end = monotonic() + 7
            while not guard.ready() and monotonic() < end:
                sleep(.04)
            if not guard.ready():
                raise RuntimeError("Watchdog did not start")
            report["watchdog"] = "ready"
        finally:
            guard.close()
        report.update(model_check(60))
    except Exception:
        report["error"] = traceback.format_exc()
    text = json.dumps(report, indent=2)
    if args:
        Path(args[0]).write_text(text, encoding="utf-8")
    if sys.stdout is not None:
        print(text)
    return int("error" in report)
