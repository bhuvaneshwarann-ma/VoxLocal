"""Dictate into the active Notepad document using Ctrl+Alt+R."""
import ctypes as C
from ctypes import wintypes as W
from pathlib import Path
import subprocess
import time

from record_mic import record_clip, sd
from record_shortcut import HOTKEY_ID, MOD_CTRL_ALT_NOREPEAT, recording_started, shortcut_pressed, user32
from transcribe_english import transcribe
from weekday_cleanup import clean_dictation


class GUIThreadInfo(C.Structure):
    _fields_ = [("size", W.DWORD), ("flags", W.DWORD)] + [
        (name, W.HWND) for name in ("active", "focus", "capture", "menu", "move", "caret")
    ] + [("caret_rect", W.RECT)]


kernel = C.WinDLL("kernel32", use_last_error=True)
kernel.OpenProcess.restype = W.HANDLE
kernel.QueryFullProcessImageNameW.argtypes = [W.HANDLE, W.DWORD, W.LPWSTR, C.POINTER(W.DWORD)]
kernel.CloseHandle.argtypes = [W.HANDLE]
user32.GetForegroundWindow.restype = W.HWND
user32.GetParent.restype = W.HWND
user32.SendMessageTimeoutW.argtypes = [
    W.HWND, W.UINT, C.c_size_t, C.c_ssize_t, W.UINT, W.UINT, C.POINTER(C.c_size_t)
]


def class_name(hwnd):
    name = C.create_unicode_buffer(128)
    user32.GetClassNameW(W.HWND(hwnd), name, len(name))
    return name.value.lower()


def process_name(pid):
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return ""
    try:
        path = C.create_unicode_buffer(32768)
        length = W.DWORD(len(path))
        if kernel.QueryFullProcessImageNameW(handle, 0, path, C.byref(length)):
            return Path(path.value).name.lower()
        return ""
    finally:
        kernel.CloseHandle(handle)


def edit_message(hwnd, message, first, second):
    result = C.c_size_t()
    return user32.SendMessageTimeoutW(hwnd, message, first, second, 2, 500, C.byref(result))


def current_target():
    window = user32.GetForegroundWindow()
    if not window or class_name(window) != "notepad":
        return None
    pid = W.DWORD()
    tid = user32.GetWindowThreadProcessId(W.HWND(window), C.byref(pid))
    if process_name(pid.value) != "notepad.exe":
        return None
    gui = GUIThreadInfo()
    gui.size = C.sizeof(gui)
    if not user32.GetGUIThreadInfo(tid, C.byref(gui)) or not gui.focus or gui.active != window:
        return None
    editor = gui.focus
    kind = class_name(editor)
    if not user32.IsChild(W.HWND(window), W.HWND(editor)):
        return None
    if kind == "edit":
        if user32.GetParent(W.HWND(editor)) != window:
            return None
    elif kind not in {"richeditd2dpt", "richeditd2d"}:
        return None
    style = user32.GetWindowLongW(W.HWND(editor), -16)
    if not style & 0x0004 or style & (0x0020 | 0x0800):  # multiline, password, read-only
        return None
    start, end = W.DWORD(), W.DWORD()
    if not edit_message(editor, 0x00B0, C.addressof(start), C.addressof(end)) or start.value != end.value:
        return None
    return window, pid.value, editor, start.value


def dictate():
    target = current_target()
    if target is None:
        print("Click a blank line in an editable Notepad document and try again.", flush=True)
        return
    clip = record_clip(recording_started, shortcut_pressed)
    if not clip:
        return
    still_there = current_target() == target
    raw = transcribe(clip)
    text = clean_dictation(raw)
    if text != raw:
        print(f'Whisper heard: {raw}', flush=True)
    print("Final text:", text or "(No speech recognized.)", flush=True)
    if not text:
        return
    if not still_there or current_target() != target:
        print("The target changed. The transcript is in this terminal.", flush=True)
        return
    buffer = C.create_unicode_buffer(text)
    if not edit_message(target[2], 0x00C2, 1, C.addressof(buffer)):  # undoable EM_REPLACESEL
        print("Notepad did not confirm delivery. Check the document before retrying.", flush=True)


def main():
    if not user32.RegisterHotKey(None, HOTKEY_ID, MOD_CTRL_ALT_NOREPEAT, ord("R")):
        raise SystemExit("Ctrl+Alt+R is unavailable. Stop the recording shortcut task first.")
    try:
        print("Ready. Click in Notepad. Ctrl+Alt+R starts and stops dictation.", flush=True)
        while True:
            if shortcut_pressed():
                try:
                    dictate()
                except (OSError, sd.PortAudioError, subprocess.CalledProcessError, SystemExit) as error:
                    print(f"Dictation stopped: {error}", flush=True)
                while shortcut_pressed():  # ignore extra presses queued while Whisper was working
                    pass
            time.sleep(0.04)
    finally:
        user32.UnregisterHotKey(None, HOTKEY_ID)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Dictation turned off.")

