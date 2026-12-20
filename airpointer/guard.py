"""Small independent Windows drag watchdog. No Qt, camera or model imports."""
import ctypes as c
from ctypes import wintypes as w
import mmap
import os
import subprocess
import sys
import uuid
from pathlib import Path
from time import monotonic

# The first byte is a button mask. Remaining bytes are ready, heartbeat and quit.
LEFT, RIGHT = 1, 2


def watch(pid, name):
    kernel = c.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.restype = w.HANDLE
    kernel.WaitForSingleObject.argtypes = (w.HANDLE, w.DWORD)
    kernel.CloseHandle.argtypes = (w.HANDLE,)
    handle = kernel.OpenProcess(0x100000, False, int(pid))
    if not handle:
        return 1
    try:
        with mmap.mmap(-1, 4, tagname=name) as state:
            state[1] = 1
            beat, last = state[2], monotonic()
            while not state[3] and kernel.WaitForSingleObject(handle, 40) == 258:
                if beat != state[2]:
                    beat, last = state[2], monotonic()
                if state[0] and monotonic() - last > .65:
                    break
            state[1] = 0
            mask = state[0]
            if mask:
                flags = (4 if mask & LEFT else 0) | (16 if mask & RIGHT else 0)
                c.windll.user32.mouse_event(flags, 0, 0, 0, 0)
                state[0] = 0
    finally:
        kernel.CloseHandle(handle)
    return 0


class Watchdog:
    def __init__(self):
        tag = "AirPointer-" + uuid.uuid4().hex
        self.state = mmap.mmap(-1, 4, tagname=tag)
        cmd = [sys.executable]
        if not getattr(sys, "frozen", False):
            cmd.append(str(Path(__file__).resolve().parent.parent / "main.py"))
        self.child = subprocess.Popen(cmd + ["--watch", str(os.getpid()), tag],
                                      creationflags=subprocess.CREATE_NO_WINDOW)

    def ready(self):
        return self.state[1] == 1 and self.child.poll() is None

    def heartbeat(self):
        self.state[2] = (self.state[2] + 1) % 256

    def close(self):
        self.state[3] = 1
        self.state.close()
        try:
            self.child.wait(timeout=1)
        except subprocess.TimeoutExpired:
            pass
