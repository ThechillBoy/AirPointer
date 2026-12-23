"""Win32 output and emergency interlock. No global input hooks or elevation."""
import ctypes as c
from ctypes import wintypes as w
from threading import Event, RLock, Thread
from .precision import Display
from .guard import LEFT, RIGHT


def displays():
    screens = []
    callback_type = c.WINFUNCTYPE(w.BOOL, w.HMONITOR, w.HDC, c.POINTER(w.RECT), w.LPARAM)

    @callback_type
    def add(_monitor, _dc, rect, _data):
        r = rect.contents
        screens.append(Display(r.left, r.top, r.right - r.left, r.bottom - r.top))
        return True

    if not c.windll.user32.EnumDisplayMonitors(None, None, add, 0) or not screens:
        raise OSError("Cannot enumerate monitors")
    return sorted(screens, key=lambda s: (s.x != 0 or s.y != 0, s.x, s.y))


class Mouse(c.Structure):
    _fields_ = [("dx", w.LONG), ("dy", w.LONG), ("data", w.DWORD), ("flags", w.DWORD),
                ("time", w.DWORD), ("extra", c.c_size_t)]


class Key(c.Structure):
    _fields_ = [("vk", w.WORD), ("scan", w.WORD), ("flags", w.DWORD),
                ("time", w.DWORD), ("extra", c.c_size_t)]


class Payload(c.Union):
    _fields_ = [("mouse", Mouse), ("key", Key)]


class Input(c.Structure):
    _fields_ = [("kind", w.DWORD), ("payload", Payload)]


def mouse(flags, data=0):
    return Input(0, Payload(mouse=Mouse(0, 0, data, flags, 0, 0)))


def key(code, up=False):
    flags = int(code >= 0xAD) | (2 if up else 0)
    return Input(1, Payload(key=Key(code, 0, flags, 0, 0)))


class Win32:
    def __init__(self):
        self.api = c.WinDLL("user32", use_last_error=True)
        self.api.SendInput.argtypes = (w.UINT, c.POINTER(Input), c.c_int)
        self.api.SendInput.restype = w.UINT

    def send(self, *events):
        packet = (Input * len(events))(*events)
        n = self.api.SendInput(len(events), packet, c.sizeof(Input))
        if n != len(events):
            for event in events[:n]:
                if event.kind == 1 and not event.payload.key.flags & 2:
                    release = key(event.payload.key.vk, True)
                    self.api.SendInput(1, c.byref(release), c.sizeof(Input))
            raise OSError("Windows blocked input. Check the active window's permissions.")

    def busy(self):
        return any(self.api.GetAsyncKeyState(k) & 0x8000 for k in (1, 2, 4, 16, 17, 18, 91, 92))

    def move(self, xy):
        if not self.api.SetCursorPos(*xy):
            raise OSError("Windows could not move the pointer.")


class Output:
    """All synthesized actions pass this lock, even a button release on stop."""
    def __init__(self, native, guard):
        self.native, self.guard = native, guard
        self.lock = RLock()
        self.armed = False

    def arm(self):
        with self.lock:
            if not self.guard.ready() or self.guard.state[0]:
                raise RuntimeError("The safety process is unavailable.")
            self.guard.heartbeat()
            self.armed = True

    def release(self):
        with self.lock:
            mask = self.guard.state[0]
            if mask:
                self.native.send(mouse(4 if mask == LEFT else 16))
                self.guard.state[0] = 0

    def disarm(self):
        with self.lock:
            self.armed = False
            self.release()

    def apply(self, actions) -> bool:
        with self.lock:
            if not self.armed:
                return False
            if not self.guard.ready():
                self.disarm()
                raise RuntimeError("Safety process stopped. Restart AirPointer.")
            self.guard.heartbeat()
            try:
                for action, value in actions:
                    if action == "up":
                        self.release()
                    elif not self.guard.state[0] and self.native.busy():
                        return False
                    elif action == "move":
                        self.native.move(value)
                    elif action in ("down", "click"):
                        if self.guard.state[0]:
                            continue
                        left = value == "Left"
                        self.guard.state[0] = LEFT if left else RIGHT
                        if action == "click":
                            self.native.send(mouse(2 if left else 8), mouse(4 if left else 16))
                            self.guard.state[0] = 0
                        else:
                            self.native.send(mouse(2 if left else 8))
                    elif action in ("vertical", "horizontal"):
                        self.native.send(mouse(0x800 if action == "vertical" else 0x1000, value))
                    elif action == "switch":
                        self.native.send(key(18), key(9), key(9, True), key(18, True))
                    elif action == "media":
                        code = {"up": 0xAF, "down": 0xAE, "play": 0xB3}[value]
                        self.native.send(key(code), key(code, True))
                return True
            except Exception:
                self.disarm()
                raise


class Hotkey(Thread):
    """Own the Windows message queue on a thread independent of Qt's event loop."""
    def __init__(self, chord, output):
        super().__init__(name="Emergency stop", daemon=True)
        self.chord, self.output = chord, output
        self.ready, self.quit, self.tripped = Event(), Event(), Event()
        self.registered = False

    def run(self):
        api = c.windll.user32
        parts = self.chord.split("+")
        mods = 0x4000 | sum({"Ctrl": 2, "Shift": 4, "Alt": 1}[v] for v in parts[:-1])
        code = 27 if parts[-1] == "Esc" else 111 + int(parts[-1][1:])
        self.registered = bool(api.RegisterHotKey(None, 74, mods, code))
        self.ready.set()
        if not self.registered:
            return
        msg = w.MSG()
        try:
            while not self.quit.wait(.008):
                if api.PeekMessageW(c.byref(msg), None, 0x312, 0x312, 1):
                    self.tripped.set()
                    break
        finally:
            try:
                self.output.disarm()
            finally:
                api.UnregisterHotKey(None, 74)
                self.registered = False

    def close(self):
        self.quit.set()
        self.join(.25)
