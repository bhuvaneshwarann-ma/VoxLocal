"""Show the active application's executable whenever the user switches apps."""
import ctypes
from ctypes import wintypes
import time

from notepad_dictation import process_name, user32


def active_app():
    window = user32.GetForegroundWindow()
    if window:
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(wintypes.HWND(window), ctypes.byref(pid))
        if pid.value:
            return process_name(pid.value) or "Unknown app"
    return "No active app"


if __name__ == "__main__":
    previous = None
    print("Switch between apps. Press Ctrl+C in this terminal to finish.", flush=True)
    try:
        while True:
            current = active_app()
            if current != previous:
                print(f"Active app: {current}", flush=True)
                previous = current
            time.sleep(0.3)
    except KeyboardInterrupt:
        pass
