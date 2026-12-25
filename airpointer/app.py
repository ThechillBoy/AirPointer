"""Qt event loop and lifecycle. Only the Dashboard can arm desktop output."""
from copy import deepcopy
from pathlib import Path
from time import perf_counter

from PySide6.QtCore import QPropertyAnimation, QTimer, Qt
from PySide6.QtWidgets import QFileDialog, QGraphicsOpacityEffect, QMainWindow

from .art import CYAN, icon
from .camera import Pipeline
from .config import BINDINGS, Settings, settings_path
from .gestures import Machine
from .guard import Watchdog
from .pages import Pages, PAGES
from .style import theme
from .windows import Hotkey, Output, Win32, displays


def fps(value):
    return f"{value:.1f} fps" if value is not None else "—"


class Window(QMainWindow, Pages):
    def __init__(self, path=None):
        super().__init__()
        self.path = path or settings_path()
        self.cfg = Settings()
        error = ""
        try:
            if self.path.exists():
                self.cfg = Settings.load(self.path)
        except (ValueError, OSError, RecursionError) as exc:
            error = f"Could not read preferences. Using defaults. {exc}"
        self.pipe = self.guard = self.output = self.hotkey = None
        self.pending = self.paused = self.live = self.closing = False
        self.warning_source = None
        self.retired = []
        self.screens = displays()
        self.last_frame = self.started = 0.
        self.build()
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self.poll)
        self.saver = QTimer(self)
        self.saver.setSingleShot(True)
        self.saver.timeout.connect(self.save)
        self.resources = QTimer(self)
        self.resources.timeout.connect(self.resource_tick)
        self.resources.start(1100)
        self.refresh()
        self.navigate(0, False)
        self.diag.write("Ready. Camera and desktop control are off.")
        if error:
            self.warn(error, "save")

    def refresh(self):
        self.setStyleSheet(theme(self.cfg.theme))
        self.update_displays()
        for key, field in self.fields.items():
            val = self.cfg.bindings[key] if key in BINDINGS else getattr(self.cfg, key)
            field.setCurrentIndex(field.findData(val))
        for key, (slider, _, factor, _) in self.controls.items():
            slider.blockSignals(True)
            slider.setValue(round(getattr(self.cfg, key) * factor))
            slider.blockSignals(False)
        self.secondary.setChecked(self.cfg.secondary)
        self.sync()
        self.new_machine()

    def update_displays(self):
        field = self.fields["display"]
        field.clear()
        field.addItem("All displays", -1)
        for i, s in enumerate(self.screens):
            field.addItem(f"{i + 1}   ·   {s.w} × {s.h}", i)
        if self.cfg.display >= len(self.screens):
            self.cfg.display = 0
        field.setCurrentIndex(field.findData(self.cfg.display))

    def sync(self):
        for field in (self.primary_hand, self.fields["dominant"]):
            field.setCurrentIndex(field.findData(self.cfg.dominant))
        for k, w in self.guide.items():
            w.setText(self.cfg.bindings[k])
        self.shortcut.setText("  +  ".join(self.cfg.shortcut.split("+")))
        self.threshold_info.setText(f"Tracking threshold   {self.cfg.confidence:.0%}     ·     "
                                    "MediaPipe reports confidence for handedness only.")
        for w in self.alt_fields:
            w.setEnabled(self.cfg.secondary)
        for k, (_, text, _, unit) in self.controls.items():
            val = getattr(self.cfg, k)
            text.setText(f"{val:.0%}" if unit == "%" else
                         f"{val:.2f}×" if unit == "×" else f"{val}{unit}")
        self.area_view.area = self.cfg.area
        w, h = map(int, self.cfg.resolution.split("x"))
        for v in self.views:
            v.aspect = w / h
            v.update()
        self.area_text()

    def area_text(self, ratio=None):
        l, t, r, b = self.cfg.area
        self.area_info.setText(f"Active area   {r-l:.0%} × {b-t:.0%}   ·   "
                               + (f"Index gap   {ratio:.0%}" if ratio is not None else "Drag a new rectangle to adjust."))

    def new_machine(self):
        i = self.cfg.display
        self.machine = Machine(self.cfg, self.screens if i < 0 else [self.screens[i]])

    def reset_tuning(self):
        default = Settings()
        for key in self.controls:
            if key != "confidence":
                setattr(self.cfg, key, getattr(default, key))
        self.refresh()
        self.saver.start(250)

    def change(self, key, value):
        current = self.cfg.bindings[key] if key in BINDINGS else getattr(self.cfg, key)
        if current == value:
            return
        if key == "dominant" and (self.armed or self.pending):
            self.pause()
        if key in ("camera", "resolution", "fps", "performance", "confidence"):
            if self.pipe:
                self.stop()
        if key in BINDINGS:
            self.cfg.bindings[key] = value
            if key == "palm" and value == "Disabled":
                self.cfg.bindings["fist"] = "Disabled"
                self.fields["fist"].setCurrentText("Disabled")
            if key == "fist" and value == "Pause":
                self.cfg.bindings["palm"] = "Resume"
                self.fields["palm"].setCurrentText("Resume")
        else:
            setattr(self.cfg, key, value)
        if key == "theme":
            self.setStyleSheet(theme(value))
        self.sync()
        self.new_machine()
        self.status()
        self.saver.start(300)

    def save(self):
        try:
            self.cfg.save(self.path)
            self.clear_warning("save")
        except (OSError, ValueError) as exc:
            self.warn(f"Could not save preferences. {exc}", "save")

    def import_config(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import settings", "", "JSON files (*.json)")
        if path:
            try:
                cfg = Settings.load(Path(path))
            except (OSError, ValueError, RecursionError) as exc:
                self.warn(f"Import failed. {exc}", "import")
                return
            self.clear_warning("import")
            self.stop()
            self.cfg = cfg
            self.refresh()
            self.save()
            self.diag.write("Preferences imported.")

    def export_config(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export settings", "AirPointer.json", "JSON files (*.json)")
        if path:
            try:
                self.cfg.save(Path(path))
                self.clear_warning("export")
                self.diag.write("Preferences exported.")
            except (OSError, ValueError) as exc:
                self.warn(f"Export failed. {exc}", "export")

    def toggle_overlay(self, checked):
        for view in self.views:
            view.overlay = checked
            view.update()

    def navigate(self, index, animate=True):
        if index != 0 and (self.pending or self.armed):
            self.pause()
        self.stack.setCurrentIndex(index)
        self.title.setText(PAGES[index][0])
        self.subtitle.setText(PAGES[index][1])
        for i, b in enumerate(self.nav):
            b.setChecked(i == index)
            b.setIcon(icon(PAGES[i][2], CYAN if i == index else "#a0adbd"))
        for view in self.views:
            view.clear("Opening camera…" if self.pipe else "Camera is off")
        if self.pipe and not self.armed:
            self.new_machine()
        if animate:
            if self.stack.graphicsEffect() is not None:
                self.fade.stop()
            effect = QGraphicsOpacityEffect(self.stack)
            self.stack.setGraphicsEffect(effect)
            self.fade = QPropertyAnimation(effect, b"opacity", self.stack)
            self.fade.setStartValue(.72)
            self.fade.setEndValue(1.)
            self.fade.setDuration(145)
            self.fade.finished.connect(lambda: self.stack.setGraphicsEffect(None))
            self.fade.start(QPropertyAnimation.DeleteWhenStopped)
        self.status()

    @property
    def armed(self):
        return bool(self.output and self.output.armed)

    def status(self):
        active = self.pipe is not None
        for b in self.start_buttons:
            b.setEnabled(not active)
        self.enable.setEnabled(active and self.live and not self.armed and not self.pending)
        self.enable.setText("Resume control" if self.paused else "Enable control")
        self.enable.setObjectName("accent" if self.enable.isEnabled() else "")
        self.enable.setIcon(icon("cursor", "#082124" if self.enable.isEnabled() else "#adb8c6"))
        self.enable.style().unpolish(self.enable)
        self.enable.style().polish(self.enable)
        self.pause_btn.setEnabled(self.armed or self.pending)
        self.stop_btn.setEnabled(active)
        self.quick_stop.setVisible(active and self.stack.currentIndex() != 0)
        state = ("Standby" if not active else "Opening camera" if not self.live else
                 "Checking safety" if self.pending else "Gesture pause" if self.armed and self.machine.paused
                 else "Control on" if self.armed else "Test mode" if self.stack.currentIndex() == 1
                 else "Paused" if self.paused else "Preview only")
        self.badge.setText("●   " + state)
        if self.stack.currentIndex() == 0:
            self.subtitle.setText(PAGES[0][1] if not active else
                                  "Waiting for the first camera frame…" if not self.live else
                                  "Checking the emergency shortcut and watchdog…" if self.pending else
                                  "Show an open palm to resume." if self.armed and self.machine.paused else
                                  f"Point with your {self.cfg.dominant.lower()} index finger.   {self.cfg.shortcut} stops control."
                                  if self.armed else
                                  f"Cursor off. Click {self.enable.text()} to move the Windows pointer.")

    def warn(self, message, source=None):
        self.warning_source = source
        self.alert.setText(message[:260])
        self.alert.show()
        self.diag.write(message)

    def clear_warning(self, source):
        if self.warning_source == source:
            self.alert.hide()

    def start(self):
        if self.pipe:
            return
        if any(t.is_alive() for t in self.retired):
            self.warn("The previous camera session is closing. Try again in a moment.")
            return
        self.alert.hide()
        self.new_machine()
        self.started = perf_counter()
        self.pipe = Pipeline(deepcopy(self.cfg))
        self.pipe.start()
        self.timer.start(10)
        for v in self.views:
            v.clear("Opening camera…")
        self.diag.write("Starting preview. Desktop control is off.")
        self.status()

    def arm(self):
        if not self.pipe or not self.live or self.armed or self.pending or self.stack.currentIndex():
            return
        self.alert.hide()
        try:
            if not self.guard or self.guard.child.poll() is not None:
                if self.guard:
                    self.guard.close()
                    self.guard = self.output = None
                self.guard = Watchdog()
            if self.output is None:
                self.output = Output(Win32(), self.guard)
            hotkey = Hotkey(self.cfg.shortcut, self.output)
            hotkey.start()
            self.hotkey = hotkey
            self.pending = True
            self.request_time = perf_counter()
            self.status()
        except Exception as exc:
            self.fail(f"Could not initialize input. {exc}")

    def check_safety(self, now):
        if self.hotkey and self.hotkey.tripped.is_set():
            self.fail("Emergency stop. All gesture input is off.")
        elif self.pending:
            if self.hotkey.ready.is_set() and not self.hotkey.registered:
                self.fail("Shortcut unavailable. Choose a different emergency shortcut in Settings.")
            elif now - self.request_time > 5:
                self.fail("The safety checks timed out. Restart AirPointer.")
            elif self.guard.ready() and self.hotkey.registered and self.last_frame > self.request_time:
                self.new_machine()
                with self.output.lock:
                    if self.hotkey.tripped.is_set() or not self.hotkey.is_alive():
                        return
                    self.output.arm()
                self.pending = self.paused = False
                self.diag.write(f"Control enabled. Emergency stop is {self.cfg.shortcut}.")
                self.status()
        elif self.hotkey and (not self.hotkey.is_alive() or not self.guard.ready()):
            self.fail("An input safeguard stopped. Control disabled.")

    def disarm(self):
        self.pending = False
        if self.output:
            try:
                self.output.disarm()
            except OSError as exc:
                self.warn(f"Release failed. {exc}")
        if self.hotkey:
            self.hotkey.close()
            self.hotkey = None

    def pause(self):
        self.disarm()
        self.paused = True
        self.new_machine()
        self.diag.write("Desktop control paused. Preview continues.")
        self.status()

    def stop(self):
        self.disarm()
        if self.pipe:
            self.pipe.stop()
            self.retired = self.pipe.workers
            self.pipe = None
            self.diag.write("Camera session stopped.")
        self.timer.stop()
        self.live = self.paused = False
        self.last_frame = 0
        self.new_machine()
        self.test_until = 0
        for v in self.views:
            v.clear()
        for w in [*self.metrics, *list(self.readouts.values())[2:]]:
            w.setText("—")
        self.test_label.setText("Waiting for preview")
        self.test_action.setText("Point first, then pinch and release.")
        self.area_text()
        self.status()

    def fail(self, message):
        self.stop()
        self.warn(message)

    def poll(self):
        try:
            now = perf_counter()
            if not self.pipe:
                return
            if self.pipe.cancel.is_set():
                self.fail(self.pipe.errors.get() if not self.pipe.errors.empty()
                          else "Camera session ended.")
                return
            result = self.pipe.output.pop()
            fresh = result is not None and now - result.stamp <= .20
            timed_out = now - self.last_frame > .40 if self.live else now - self.started > 18
            # A modal dialog can stall the preview timer while capture continues.
            if timed_out and (self.armed or self.pending or not fresh):
                self.fail("Camera or tracking stalled. Check the camera and start a new preview.")
                return
            self.check_safety(now)
            if not self.pipe or result is None:
                return
            if not fresh:
                events = self.machine.lost()
                if events and self.armed:
                    self.output.apply(events)
                return
            self.last_frame = result.stamp
            if not self.live:
                self.live = True
                self.diag.write(f"{result.device} connected.")
                self.status()
            paused = self.machine.paused
            events = self.machine.process(result.hands, result.stamp)
            if self.armed and self.stack.currentIndex() == 0 and not self.pipe.cancel.is_set():
                if not self.output.apply(events):
                    # Discard blocked moves and drags so they cannot affect the next gesture.
                    self.machine.lost()
            if paused != self.machine.paused:
                self.status()
            self.render_result(result, events)
        except Exception as exc:
            self.fail(f"Session ended. {type(exc).__name__} · {exc}")

    def render_result(self, result, events):
        page = self.stack.currentIndex()
        if page < len(self.views):
            self.views[page].show_frame(result)
        name = self.machine.label
        if not result.hands and not self.machine.paused:
            name = "No hand"
        elif name == "Waiting for hand":
            name = "Show " + self.cfg.dominant.lower() + " hand"
        if page == 0 and self.live and self.armed and not self.machine.paused:
            side = self.cfg.dominant.lower()
            if result.hands and all(h.side != self.cfg.dominant for h in result.hands):
                hint = f"{result.hands[0].side} hand detected. Show your {side} hand or change the hand above the preview."
            elif name == "Resting":
                hint = "Extend just your index finger and curl the other fingers."
            elif name == "Index finger" and self.machine.action != "Move cursor":
                hint = "Set Index finger to Move cursor in Gesture Studio."
            elif name == "Index finger" and self.machine.cursor.last:
                x, y = self.machine.cursor.last
                hint = f"Pointer target   {x}, {y} px     ·     {self.cfg.shortcut} stops control."
            else:
                hint = f"Point with your {side} index finger.   {self.cfg.shortcut} stops control."
            self.subtitle.setText(hint)
        self.metrics[0].setText(name)
        self.metrics[1].setText(fps(result.inference_rate))
        self.metrics[2].setText(f"{result.latency:.1f} ms")
        if page == 1:
            if self.machine.cursor.last and name == "Index finger" and self.machine.action == "Move cursor":
                x, y = self.machine.cursor.last
                self.test_action.setText(f"Pointer position   ·   {x}, {y} px")
                self.test_until = perf_counter() + .12
            self.test_label.setText(name)
            if events and any(ev[0] != "move" for ev in events):
                self.test_until = perf_counter() + .65
                action, value = events[0]
                self.test_action.setText(f"Test event   ·   {action.title()} {value or ''}")
            elif perf_counter() > getattr(self, "test_until", 0):
                self.test_action.setText(self.machine.action or "Show the dominant hand to begin.")
        if page == 2:
            self.area_text(self.machine.ratio)
        h, w = result.frame.shape[:2]
        scores = "  ·  ".join(f"{hand.side} {hand.score:.0%}" for hand in result.hands)
        values = (fps(result.capture_rate), fps(result.inference_rate), f"{result.latency:.1f} ms",
                  str(result.skipped), result.device, f"{w} × {h}", scores or "—")
        for widget, value in zip(list(self.readouts.values())[2:], values):
            widget.setText(value)

    def resource_tick(self):
        for w, value in zip(self.readouts.values(), self.diag.resources()):
            w.setText(value)
        try:
            current = displays()
            if current != self.screens:
                self.stop()
                self.screens = current
                self.update_displays()
                self.warn("Display layout changed. Confirm your display in Calibration.")
        except OSError as exc:
            self.fail(str(exc))

    def shutdown(self):
        if self.closing:
            return
        self.closing = True
        self.stop()
        if self.guard:
            self.guard.close()
        if self.saver.isActive():
            self.saver.stop()
            self.save()
        for thread in self.retired:
            if thread.is_alive():
                thread.join(.5)

    def closeEvent(self, event):
        self.shutdown()
        event.accept()
