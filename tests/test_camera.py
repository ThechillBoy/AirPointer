from threading import Event
from unittest import TestCase
from unittest.mock import Mock, patch

from airpointer.camera import open_device, Rate
from airpointer.config import Settings


class DeviceTests(TestCase):
    def test_auto_selection_checks_first_frame(self):
        offline = Mock()
        offline.open.return_value = False
        broken = Mock()
        broken.read.return_value = False, None
        valid = Mock()
        frame = object()
        valid.read.return_value = True, frame
        valid.getBackendName.return_value = "DSHOW"
        with patch("airpointer.camera.cv2.VideoCapture", side_effect=[offline, broken, valid]):
            device, name, first = open_device(Settings(), Event())
            self.assertIs(device, valid)
            self.assertIs(first, frame)
            self.assertIn("Camera 1", name)
            offline.release.assert_called_once()
            broken.release.assert_called_once()

    def test_cancel_before_probe(self):
        stopped = Event()
        stopped.set()
        with patch("airpointer.camera.cv2.VideoCapture") as constructor:
            self.assertIsNone(open_device(Settings(), stopped))
            constructor.assert_not_called()

    def test_manual_selection_does_not_switch_camera(self):
        dev = Mock()
        dev.open.return_value = False
        with patch("airpointer.camera.cv2.VideoCapture", return_value=dev):
            with self.assertRaises(RuntimeError):
                open_device(Settings(camera=3), Event())
            self.assertEqual([call.args[0] for call in dev.open.call_args_list], [3, 3])

    def test_rate_requires_time_window(self):
        rate = Rate()
        self.assertIsNone(rate.tick(0))
        for i in range(1, 31):
            measured = rate.tick(i / 30)
        self.assertAlmostEqual(measured, 30)
