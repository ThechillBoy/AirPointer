"""Briefly register the emergency shortcut and post to our own thread only."""
import ctypes
from pathlib import Path
import sys
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from airpointer.config import Settings
from airpointer.windows import Hotkey

if __name__ == "__main__":
    output = Mock()
    hotkey = Hotkey(Settings().shortcut, output)
    hotkey.start()
    try:
        if not hotkey.ready.wait(2) or not hotkey.registered:
            raise RuntimeError("Windows denied registration or the shortcut is already in use.")
        # This does not generate keystrokes or interact with other windows.
        if not ctypes.windll.user32.PostThreadMessageW(hotkey.native_id, 0x0312, 74, 0):
            raise ctypes.WinError()
        hotkey.join(1)
        assert hotkey.tripped.is_set() and not hotkey.is_alive()
        output.disarm.assert_called_once()
        print("Emergency shortcut registered, received a private test message and disarmed.")
    finally:
        hotkey.close()
