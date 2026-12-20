"""Exercise the actual MediaPipe runtime and optional upstream stills."""
from pathlib import Path
import os
import unittest
from unittest.mock import Mock

import cv2
import numpy as np
from airpointer.camera import preview_frame
from airpointer.config import Settings
from airpointer.gestures import Machine
from airpointer.precision import Display
from airpointer.windows import Output
from airpointer.tracking import Hand
from airpointer.tracking import model_check, Tracker
from airpointer.recognition import recognize


class ModelTests(unittest.TestCase):
    def test_mirror_changes_only_horizontal_position(self):
        camera = np.arange(60, dtype=np.uint8).reshape(4, 5, 3)
        points = np.tile([.17, .21, -.06], (21, 1))
        tracker = Mock()
        tracker.detect.return_value = [Hand("Right", .96, points, 1.25)]
        view, hands = preview_frame(tracker, camera, 1.)
        self.assertIs(tracker.detect.call_args.args[0], camera)
        np.testing.assert_array_equal(view, camera[:, ::-1])
        self.assertEqual(hands[0].side, "Right")
        np.testing.assert_allclose(hands[0].points[8], [.83, .21, -.06])
        np.testing.assert_allclose(points[8], [.17, .21, -.06])

    @unittest.skipUnless(os.environ.get("AIRPOINTER_FIXTURES"), "Optional MediaPipe still images")
    def test_camera_to_cursor_both_hands(self):
        photo = cv2.imread(str(Path(os.environ["AIRPOINTER_FIXTURES"]) / "pointing_up.jpg"))
        for side, image in (("Right", photo), ("Left", cv2.flip(photo, 1))):
            with self.subTest(side=side):
                tracker = Tracker()
                try:
                    native = Mock()
                    native.busy.return_value = False
                    output = Output(native, Mock(state=bytearray(4)))
                    output.arm()
                    machine = Machine(Settings(dominant=side), [Display(0, 0, 1920, 1080)])
                    for i in range(12):
                        # Shift the real photo to the left in raw camera space.
                        frame = cv2.copyMakeBorder(image, 0, 0, 66 - 6*i, 6*i, cv2.BORDER_REPLICATE)
                        _, hands = preview_frame(tracker, frame, i * .04)
                        self.assertEqual([h.side for h in hands], [side])
                        output.apply(machine.process(hands, i * .04))
                    self.assertEqual(machine.label, "Index finger")
                    xs = [call.args[0][0] for call in native.move.call_args_list]
                    self.assertGreater(len(xs), 5)
                    self.assertGreater(xs[-1] - xs[0], 100)
                    native.send.assert_not_called()
                finally:
                    tracker.close()

    def test_empty_image(self):
        self.assertEqual(model_check(4)["no_hand_frames"], 4)

    @unittest.skipUnless(os.environ.get("AIRPOINTER_FIXTURES"), "Optional MediaPipe still images")
    def test_hand_photos(self):
        folder = Path(os.environ["AIRPOINTER_FIXTURES"])
        for name, expected, count in (("pointing_up", "point", 1), ("fist", "fist", 1),
                                      ("victory", "two", 1), ("right_hands", "palm", 2)):
            with self.subTest(image=name):
                image = cv2.imread(str(folder / (name + ".jpg")))
                self.assertIsNotNone(image)
                for side, frame in (("Right", image), ("Left", cv2.flip(image, 1))):
                    tracker = Tracker()
                    try:
                        for n in range(4):
                            hands = tracker.detect(frame, n * .033)
                        self.assertEqual(len(hands), count)
                        for h in hands:
                            self.assertEqual(h.side, side)
                            self.assertEqual(h.points.shape, (21, 3))
                            self.assertEqual(recognize(h, .32).name, expected)
                    finally:
                        tracker.close()
