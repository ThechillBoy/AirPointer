import ctypes
import unittest
from unittest.mock import Mock
from airpointer.config import Settings
from airpointer.gestures import Machine
from airpointer.recognition import Pose
from airpointer.precision import Display, bounds, map_point, on_screen, Cursor
from airpointer.camera import Latest
from airpointer.windows import Input, Output


def pose(name, y=.5, x=.5):
    return Pose(name, (x, y), (x, y), .2 if name == "index" else 1.,
                .2 if name == "middle" else 1.)


class TestGestures(unittest.TestCase):
    def setUp(self):
        self.cfg = Settings()
        self.m = Machine(self.cfg, [Display(0, 0, 1920, 1080)])
        self.time = 0

    def feed(self, main, n=4, alt=None, dt=.04, **kwargs):
        actions = []
        for _ in range(n):
            self.time += dt
            actions += self.m.step(pose(main, **kwargs), alt, self.time)
        return actions

    def test_click_once(self):
        self.feed("point")
        self.assertFalse(self.feed("index"))
        self.assertEqual(self.feed("neutral", 6), [("click", "Left")])

    def test_release_before_drag_delay_at_15_fps(self):
        self.cfg.hold_ms = 250
        for pinch, button in (("index", "Left"), ("middle", "Right")):
            with self.subTest(pinch=pinch):
                self.feed("point", dt=1/15)
                self.assertFalse(self.feed(pinch, 3, dt=1/15))
                self.assertEqual(self.feed("neutral", 2, dt=1/15), [("click", button)])

    def test_open_pose_change_does_not_extend_pinch(self):
        self.feed("point")
        self.feed("index", 11)
        self.assertFalse(self.feed("neutral", 1))
        self.assertEqual(self.feed("point", 1), [("click", "Left")])

    def test_brief_release_does_not_confirm_a_later_pinch(self):
        self.feed("point")
        self.feed("index")
        self.assertFalse(self.feed("neutral", 1))
        self.assertFalse(self.feed("index", 1))
        self.assertFalse(self.feed("point", 1))
        self.assertEqual(self.feed("point", 1), [("click", "Left")])

    def test_repeated_clicks_after_confirmed_point(self):
        self.feed("point", dt=1/15)
        for _ in range(2):
            self.feed("middle", dt=1/15)
            self.assertEqual(self.feed("point", 2, dt=1/15), [("click", "Right")])

    def test_cooldown(self):
        self.cfg.cooldown = 1000
        self.feed("point")
        self.feed("index")
        self.assertEqual(self.feed("neutral", 5), [("click", "Left")])
        self.feed("index")
        self.assertFalse(self.feed("neutral", 5))

    def test_secondary_volume_and_switch(self):
        self.cfg.secondary = True
        self.feed("palm", 6)
        self.feed("palm", alt=pose("index"))
        self.assertEqual(self.feed("palm", 2, pose("index", y=.46)), [("media", "up")])
        self.feed("palm", 7)
        self.feed("palm", alt=pose("point"))
        self.assertEqual(self.feed("palm", 10, pose("point", x=.7)), [("switch", None)])

    def test_disabled_drag(self):
        self.cfg.bindings["hold"] = "Disabled"
        self.feed("point")
        self.assertFalse(self.feed("index", 20))
        self.assertFalse(self.feed("neutral"))

    def test_stale_drag(self):
        self.feed("point")
        self.feed("index", 16)
        self.time += .3
        self.assertEqual(self.feed("index", 1), [("up", None)])

    def test_custom_mapping(self):
        self.cfg.bindings["index"] = "Right click"
        self.feed("point")
        self.feed("index")
        self.assertEqual(self.feed("neutral"), [("click", "Right")])

    def test_no_click_on_loss(self):
        self.feed("point")
        self.feed("index")
        self.assertFalse(self.m.lost())
        self.assertFalse(self.feed("neutral"))

    def test_right_click(self):
        self.feed("palm", 6)
        self.feed("middle")
        self.assertEqual(self.feed("neutral"), [("click", "Right")])

    def test_debounce(self):
        self.feed("point")
        self.feed("index", 1)
        self.assertFalse(self.feed("neutral"))

    def test_appearance_pinched(self):
        self.assertFalse(self.feed("index", 20))
        self.assertFalse(self.feed("neutral"))

    def test_lost_drag(self):
        self.feed("point")
        self.assertEqual(self.feed("index", 14).count(("down", "Left")), 1)
        self.assertEqual(self.m.process([], self.time), [("up", None)])
        self.assertFalse(self.m.lost())

    def test_drag_release(self):
        self.feed("point")
        self.feed("index", 14)
        self.assertEqual(self.feed("neutral"), [("up", None)])

    def test_drag_starts_at_last_pointer_pixel(self):
        for gain in (.5, 1., 1.5):
            with self.subTest(gain=gain):
                self.m.lost()
                self.cfg.sensitivity = gain
                self.feed("point", x=.3)
                pointer = self.feed("point", 1, x=.5)[-1][1]
                self.assertIn(("down", "Left"), self.feed("index", 14, x=.5))
                self.assertEqual(self.m.cursor.last, pointer)
                drop = self.feed("index", 1, x=.6)[-1][1]
                self.feed("palm", 6, x=.6)
                self.assertIn(("down", "Left"), self.feed("index", 14, x=.6))
                self.assertEqual(self.m.cursor.last, drop)

    def test_drop_clears_pending_tap_immediately(self):
        self.feed("point")
        self.feed("index", 16)
        self.assertEqual(self.feed("point", 1), [("up", None)])
        self.assertFalse(self.m.pinched)
        self.assertFalse(self.m.dragging)
        self.assertFalse(any(action == "click" for action, _ in self.feed("point")))

    def test_handoff(self):
        self.feed("point")
        self.feed("index")
        self.assertFalse(self.feed("middle"))
        self.assertFalse(self.feed("neutral"))

    def test_pause_survives_loss(self):
        self.feed("fist", 6)
        self.m.lost()
        self.assertFalse(self.feed("point"))
        self.feed("palm", 6)
        self.assertTrue(self.feed("point"))

    def test_scroll(self):
        self.feed("two")
        self.assertEqual(self.feed("two", y=.45), [("vertical", 120)])

    def test_interrupted_scroll_requires_new_motion(self):
        self.feed("two", y=.3)
        self.feed("neutral", 1, y=.5)
        self.assertFalse(self.feed("two", y=.7))
        self.assertEqual(self.feed("two", y=.65), [("vertical", 120)])

    def test_secondary(self):
        self.cfg.secondary = True
        self.feed("palm", 6)
        self.assertEqual(self.feed("palm", 10, pose("middle")), [("media", "play")])
        self.assertFalse(self.feed("point", alt=pose("middle"))[1:])
        self.feed("palm", alt=pose("two"))
        self.assertEqual(self.feed("palm", alt=pose("two", x=.56)), [("horizontal", 120)])

    def test_secondary_reappearing_is_not_a_swipe(self):
        self.cfg.secondary = True
        self.feed("palm", 6)
        self.feed("palm", alt=pose("point", x=.25))
        self.feed("palm", 2)
        self.assertFalse(self.feed("palm", alt=pose("point", x=.55)))
        self.assertEqual(self.feed("palm", alt=pose("point", x=.75)), [("switch", None)])

    def test_secondary_tracking_jump_is_not_a_swipe(self):
        self.cfg.secondary = True
        self.feed("palm", 6)
        self.feed("palm", alt=pose("point", x=.15))
        self.assertFalse(self.feed("palm", alt=pose("point", x=.85)))
        self.assertEqual(self.feed("palm", alt=pose("point", x=.65)), [("switch", None)])


class TestInfrastructure(unittest.TestCase):
    def test_mailbox(self):
        slot = Latest()
        slot.put(1)
        slot.put(2)
        self.assertEqual(slot.pop(), 2)
        self.assertEqual(slot.skipped, 1)
        self.assertIsNone(slot.pop())

    def test_displays(self):
        screens = [Display(-1024, 0, 1024, 768), Display(0, 0, 1920, 1080)]
        self.assertEqual(map_point((0, 1), (.1, .1, .9, .9), bounds(screens), 1), (-1024, 1079))
        self.assertEqual(on_screen((-1000, 1040), screens), (-1000, 767))

    def test_dead_zone(self):
        cursor = Cursor(Settings(), [Display(0, 0, 1920, 1080)])
        self.assertIsNotNone(cursor.update((.5, .5), 0))
        self.assertIsNone(cursor.update((.501, .5), .03))
        self.assertIsNotNone(cursor.update((.6, .6), .06))

    def test_dead_zone_allows_reaching_edges_without_jitter(self):
        screen = Display(-1920, 0, 1920, 1080)
        cursor = Cursor(Settings(smoothing=0), [screen])
        cursor.update((.879, .879), 0)
        self.assertEqual(cursor.update((1., 1.), .04), (-1, 1079))
        self.assertIsNone(cursor.update((1., 1.), .08))
        self.assertIsNone(cursor.update((1., .879), .12))
        cursor.update((.121, .121), .16)
        self.assertEqual(cursor.update((0., 0.), .20), (-1920, 0))

    def test_dead_zone_distinguishes_monitor_gap_from_shared_edge(self):
        cfg = Settings(area=(0., 0., 1., 1.), smoothing=0)
        cursor = Cursor(cfg, [Display(-1024, 0, 1024, 768), Display(0, 0, 1920, 1080)])
        cursor.update((.1, 765/1079), 0)
        self.assertEqual(cursor.update((.1, 1.), .04), (-730, 767))
        cursor.update((1022/2943, .5), .08)
        self.assertIsNone(cursor.update((1024/2943, .5), .12))

    def test_interlock(self):
        self.assertEqual(ctypes.sizeof(Input), 40)
        guard, native = Mock(state=bytearray(4)), Mock()
        native.busy.return_value = False
        output = Output(native, guard)
        output.apply([("down", "Left")])
        native.send.assert_not_called()
        output.arm()
        output.apply([("down", "Left")])
        self.assertEqual(guard.state[0], 1)
        output.disarm()
        output.disarm()
        self.assertEqual(native.send.call_count, 2)
        self.assertFalse(guard.state[0])

    def test_config(self):
        for invalid in ({"area": [1, 2]}, {"confidence": float("nan")}, {"fps": "30"},
                        {"shortcut": "Ctrl+Alt+Del"}, {"bindings": {}}, {"camera": False}):
            with self.assertRaises(ValueError):
                Settings.parse(invalid)
