"""Toggle VoxLocal recording with Ctrl+Alt+R, even in another app."""
import ctypes
from ctypes import wintypes
import time
import winsound

from record_mic import record_clip, sd

WM_HOTKEY = 0x0312
MOD_CTRL_ALT_NOREPEAT = 0x0002 | 0x0001 | 0x4000
HOTKEY_ID = 1
user32 = ctypes.WinDLL("user32", use_last_error=True)


def shortcut_pressed():
    message = wintypes.MSG()
    while user32.PeekMessageW(ctypes.byref(message), None, WM_HOTKEY, WM_HOTKEY, 1):
        if message.message == WM_HOTKEY and message.wParam == HOTKEY_ID:
            return True
    return False


def recording_started():
    print("Recording. Press Ctrl+Alt+R again to save.", flush=True)
    winsound.MessageBeep(winsound.MB_OK)


def main():
    if not user32.RegisterHotKey(None, HOTKEY_ID, MOD_CTRL_ALT_NOREPEAT, ord("R")):
        raise SystemExit(f"Cannot register Ctrl+Alt+R. Close any other shortcut task and retry. "
                         f"Windows error {ctypes.get_last_error()}.")
    try:
        print("Ready. Ctrl+Alt+R starts or stops recording. Ctrl+C in this terminal exits.", flush=True)
        while True:
            if shortcut_pressed():
                try:
                    clip = record_clip(recording_started, shortcut_pressed)
                    if clip:
                        winsound.MessageBeep(winsound.MB_ICONASTERISK)
                except (OSError, sd.PortAudioError) as error:
                    print(f"Recording failed: {error}", flush=True)
                print("Ready for another recording.", flush=True)
            time.sleep(0.04)
    finally:
        user32.UnregisterHotKey(None, HOTKEY_ID)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Recording shortcut turned off.")
