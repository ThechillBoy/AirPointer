"""No live keyboard or mouse injection. The Win32 emitter is replaced in full."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
import unittest
from unittest.mock import Mock, patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
import numpy as np
from airpointer.app import Window
from airpointer.camera import Pipeline, Result
from airpointer.config import Settings
from airpointer.recognition import Pose, recognize
from airpointer.tracking import Hand
from airpointer.windows import Output


class SafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "cfg.json"
        self.w = Window(self.path)
        self.addCleanup(self.w.close)
        self.native = Mock()
        self.native.busy.return_value = False
        self.guard = Mock(state=bytearray(4))
        self.w.guard = self.guard
        self.w.output = Output(self.native, self.guard)
        with patch.object(Pipeline, "start"):
            self.w.start()
        self.w.timer.stop()

    def frame(self, age=0, hands=()):
        self.w.pipe.output.put(Result(np.zeros((240, 320, 3), np.uint8), hands,
                                      perf_counter() - age, None, None, 0., "fixture", 0))
        self.w.poll()

    def drag(self):
        self.frame()
        self.w.output.arm()
        self.w.output.apply([("down", "Left")])
        self.assertTrue(self.guard.state[0])

    def test_no_implicit_activation(self):
        self.frame()
        self.assertTrue(self.w.live)
        self.assertFalse(self.w.armed)
        self.native.send.assert_not_called()
        self.native.move.assert_not_called()

    def test_stop_releases(self):
        self.drag()
        self.w.stop()
        self.assertFalse(self.guard.state[0])
        self.assertFalse(self.w.armed)
        self.assertTrue(all(v.frame is None for v in self.w.views))

    def test_navigation_disarms(self):
        self.drag()
        self.w.navigate(1, False)
        self.assertFalse(self.w.armed)
        self.assertFalse(self.guard.state[0])
        self.w.navigate(0, False)
        self.assertFalse(self.w.armed)

    def test_dashboard_hand_switch_releases_and_syncs(self):
        self.drag()
        self.w.primary_hand.activated.emit(self.w.primary_hand.findData("Left"))
        self.assertFalse(self.w.armed)
        self.assertFalse(self.guard.state[0])
        self.assertEqual(self.w.fields["dominant"].currentData(), "Left")
        self.assertIn("Resume control", self.w.subtitle.text())
        self.w.change("dominant", "Right")
        self.assertEqual(self.w.primary_hand.currentData(), "Right")

    def test_reselecting_current_options_keeps_session(self):
        self.frame()
        self.w.output.arm()
        hand = self.w.primary_hand
        hand.activated.emit(hand.currentIndex())
        self.assertTrue(self.w.armed)
        self.w.navigate(3, False)
        camera = self.w.fields["camera"]
        camera.activated.emit(camera.currentIndex())
        self.assertTrue(self.w.live)
        camera.activated.emit(camera.findData(1))
        self.assertIsNone(self.w.pipe)

    def test_capture_failure(self):
        self.drag()
        self.w.pipe.errors.put("Read failure")
        self.w.pipe.cancel.set()
        self.w.poll()
        self.assertIsNone(self.w.pipe)
        self.assertFalse(self.guard.state[0])
        self.assertIn("Read failure", self.w.alert.text())

    def test_cancel_without_error_disarms(self):
        self.drag()
        self.w.pipe.cancel.set()
        self.w.poll()
        self.assertFalse(self.w.armed)
        self.assertFalse(self.guard.state[0])
        self.assertIsNone(self.w.pipe)

    def test_stop_discards_pointer_history(self):
        self.w.machine.cursor.last = (400, 260)
        self.w.machine.last_palm = (.4, .5)
        self.w.stop()
        self.assertIsNone(self.w.machine.cursor.last)
        self.assertIsNone(self.w.machine.last_palm)

    def test_freeze(self):
        self.drag()
        self.w.last_frame -= .5
        self.w.poll()
        self.assertIsNone(self.w.pipe)
        self.assertFalse(self.w.armed)
        self.assertFalse(self.guard.state[0])

    def test_delayed_preview_accepts_only_a_fresh_frame(self):
        self.frame()
        self.w.navigate(3, False)
        self.w.last_frame -= 1
        self.frame()
        self.assertTrue(self.w.live)
        self.w.last_frame -= 1
        self.frame(.25)
        self.assertIsNone(self.w.pipe)

    def test_delayed_control_stops_even_with_a_fresh_frame(self):
        self.drag()
        self.w.last_frame -= 1
        self.frame()
        self.assertFalse(self.guard.state[0])
        self.assertIsNone(self.w.pipe)

    def test_expired_result(self):
        self.frame(.25)
        self.assertFalse(self.w.live)

    def test_expired_frame_cancels_pinch_and_releases_drag(self):
        self.drag()
        self.w.machine.pinched = self.w.machine.dragging = True
        self.w.last_frame -= .30
        previous = self.w.last_frame
        self.frame(.22)
        self.assertFalse(self.w.machine.pinched)
        self.assertFalse(self.guard.state[0])
        self.assertEqual(self.w.last_frame, previous)

    def test_unavailable_shortcut(self):
        self.frame()
        self.w.pending = True
        self.w.hotkey = Mock(registered=False)
        self.w.hotkey.tripped.is_set.return_value = False
        self.w.check_safety(perf_counter())
        self.assertFalse(self.w.armed)
        self.assertIn("Shortcut unavailable", self.w.alert.text())

    def test_hotkey_start_failure_stops_preview(self):
        self.frame()
        self.guard.child.poll.return_value = None
        with patch("airpointer.app.Hotkey.start", side_effect=RuntimeError("start failed")):
            self.w.arm()
        self.assertIsNone(self.w.pipe)
        self.assertIn("start failed", self.w.alert.text())

    def test_watchdog_restart_failure_drops_closed_output(self):
        self.frame()
        self.guard.child.poll.return_value = 1
        self.guard.close.side_effect = self.guard.state.clear
        with patch("airpointer.app.Watchdog", side_effect=OSError("restart failed")):
            self.w.arm()
        self.assertIsNone(self.w.pipe)
        self.assertIsNone(self.w.output)
        self.assertIn("restart failed", self.w.alert.text())

    def test_emergency(self):
        self.drag()
        self.w.hotkey = Mock()
        self.w.check_safety(perf_counter())
        self.assertIsNone(self.w.pipe)
        self.assertFalse(self.guard.state[0])
        self.assertFalse(self.w.armed)

    def test_settings_round_trip(self):
        self.w.change("area", (.2, .2, .8, .8))
        self.w.change("smoothing", .42)
        self.w.change("palm", "Disabled")
        self.w.save()
        cfg = Settings.load(self.path)
        self.assertEqual(cfg.area, (.2, .2, .8, .8))
        self.assertEqual(cfg.bindings["fist"], "Disabled")
        self.assertEqual(cfg.smoothing, .42)

    def test_settings_retry_clears_previous_error(self):
        dialog = "airpointer.app.QFileDialog"
        with patch(dialog + ".getOpenFileName", return_value=(str(self.path), "")):
            self.w.import_config()
            self.assertFalse(self.w.alert.isHidden())
            self.w.save()
            self.assertFalse(self.w.alert.isHidden())
            self.w.import_config()
            self.assertTrue(self.w.alert.isHidden())
        with patch(dialog + ".getSaveFileName", return_value=(str(self.path), "")):
            with patch.object(Settings, "save", side_effect=OSError("write failed")):
                self.w.export_config()
            self.assertFalse(self.w.alert.isHidden())
            self.w.export_config()
            self.assertTrue(self.w.alert.isHidden())

    def test_calibration_preview_with_landmarks(self):
        view = self.w.area_view
        view.resize(400, 300)
        hand = Hand("Right", 1., np.full((21, 3), .5), 4/3)
        frame = np.full((300, 400, 3), 255, np.uint8)
        view.show_frame(Result(frame, [hand], 0, None, None, 0, "fixture", 0))
        image = view.grab().toImage()
        self.assertGreater(image.pixelColor(image.width() // 4, image.height() // 4).red(), 200)

    def test_calibration_accepts_exact_minimum(self):
        view = self.w.area_view
        view.resize(400, 300)
        QTest.mousePress(view, Qt.LeftButton, pos=QPoint(80, 60))
        QTest.mouseRelease(view, Qt.LeftButton, pos=QPoint(140, 105))
        self.assertEqual(self.w.cfg.area, (.2, .2, .35, .35))

    def test_interrupted_calibration_never_commits(self):
        view = self.w.area_view
        view.resize(400, 300)
        QTest.mousePress(view, Qt.LeftButton, pos=QPoint(80, 60))
        QTest.mousePress(view, Qt.RightButton, pos=QPoint(200, 150))
        QTest.mouseRelease(view, Qt.RightButton, pos=QPoint(200, 150))
        self.assertEqual(self.w.cfg.area, Settings.area)
        view.clear()
        QTest.mouseRelease(view, Qt.LeftButton, pos=QPoint(300, 200))
        self.assertEqual(self.w.cfg.area, Settings.area)

    def test_corrupt_preferences(self):
        self.path.write_text("bad JSON")
        another = Window(self.path)
        try:
            self.assertEqual(another.cfg, Settings())
            self.assertIn("Using defaults", another.alert.text())
            another.save()
            self.assertTrue(another.alert.isHidden())
        finally:
            another.close()

    def test_failed_save_preserves_file_and_removes_partial_copy(self):
        Settings().save(self.path)
        with patch("airpointer.config.json.dump", side_effect=OSError("Disk full")):
            self.w.save()
        self.assertIn("Disk full", self.w.alert.text())
        self.assertEqual(Settings.load(self.path), Settings())
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_busy_desktop(self):
        self.w.output.arm()
        self.native.busy.return_value = True
        self.w.output.apply([("move", (42, 24)), ("click", "Left")])
        self.native.move.assert_not_called()
        self.native.send.assert_not_called()

    def test_stationary_target_after_blocked_move(self):
        self.w.output.arm()
        self.native.busy.return_value = True
        hand = Hand("Right", 1., np.zeros((21, 3)), 4/3)
        point = Pose("point", (.5, .5), (.5, .5), 1., 1.)
        with patch("airpointer.gestures.recognize", return_value=point):
            self.frame(.15, [hand])
            self.frame(.10, [hand])
            self.native.move.assert_not_called()
            self.native.busy.return_value = False
            self.frame(.05, [hand])
            self.frame(0, [hand])
        self.native.move.assert_called_once_with(self.w.machine.cursor.last)

    def test_failed_press_cleanup(self):
        self.w.output.arm()
        self.native.send.side_effect = [OSError("input failed"), None]
        with self.assertRaises(OSError):
            self.w.output.apply([("down", "Left")])
        self.assertFalse(self.guard.state[0])
        self.assertFalse(self.w.armed)
        self.assertEqual(self.native.send.call_count, 2)


class GeometryTests(unittest.TestCase):
    def hand(self, gap):
        p = np.zeros((21, 3))
        p[5, 0] = -.35
        p[17, 0] = .35
        p[[5, 9, 13, 17], 1] = 1.
        p[[6, 10, 14, 18], 1] = 1.3
        p[[8, 12, 16, 20], 1] = (1.65, 1.6, 1.7, 1.6)
        p[8, 0] = -.35
        p[12, 0] = .3
        p[4] = p[8] + (0, gap, 0)
        return Hand("Right", .99, p, 1.)

    def test_pinch_scale_and_hysteresis(self):
        hand = self.hand(.26)
        self.assertEqual(recognize(hand, .32).name, "index")
        hand.points[:] *= .25
        self.assertEqual(recognize(hand, .32).name, "index")
        self.assertNotEqual(recognize(self.hand(.38), .32).name, "index")
        self.assertEqual(recognize(self.hand(.38), .32, "index").name, "index")
        self.assertNotEqual(recognize(self.hand(.50), .32, "index").name, "index")

    def test_fist_beats_held_pinch(self):
        hand = self.hand(.14)
        hand.points[[4, 8, 12, 16, 20], 1] = .75
        self.assertEqual(recognize(hand, .32, "index").name, "fist")
