"""Explicitly insert reviewed text into the foreground app using clipboard paste."""
import ctypes as C
from ctypes import wintypes as W
import os
import time
import threading
import queue

u = C.WinDLL("user32", use_last_error=True)
u.GetForegroundWindow.restype = W.HWND
u.GetWindowThreadProcessId.argtypes = [W.HWND, C.POINTER(W.DWORD)]
u.GetAsyncKeyState.argtypes = [C.c_int]
u.GetAsyncKeyState.restype = C.c_short


class Keyboard(C.Structure):
    _fields_ = [("vk", W.WORD), ("scan", W.WORD), ("flags", W.DWORD),
                ("time", W.DWORD), ("extra", C.c_size_t)]


class Mouse(C.Structure):
    _fields_ = [("x", W.LONG), ("y", W.LONG), ("data", W.DWORD),
                ("flags", W.DWORD), ("time", W.DWORD), ("extra", C.c_size_t)]


class Payload(C.Union):
    _fields_ = [("keyboard", Keyboard), ("mouse", Mouse)]


class Input(C.Structure):
    _fields_ = [("type", W.DWORD), ("payload", Payload)]


u.SendInput.argtypes = [W.UINT, C.POINTER(Input), C.c_int]
u.SendInput.restype = W.UINT


class AppInsertion:
    def __init__(self, root, preview):
        self.root, self.preview = root, preview
        self.pending = None
        self.registered = True
        self.record_registered = True
        self.messages = queue.Queue()
        self.stopped = threading.Event()
        threading.Thread(target=self.listen, daemon=True).start()
        root.after(50, self.poll)

    def listen(self):
        registered = []
        try:
            for identifier, letter in ((27, "V"), (28, "R")):
                if u.RegisterHotKey(None, identifier, 0x4003, ord(letter)):
                    registered.append(identifier)
                else:
                    self.messages.put(("error", f"Ctrl+Alt+{letter} is in use. Close earlier VoxLocal tasks."))
            while not self.stopped.is_set():
                message = W.MSG()
                while u.PeekMessageW(C.byref(message), None, 0x0312, 0x0312, 1):
                    self.messages.put(("key", message.wParam))
                self.stopped.wait(0.02)
        finally:
            for identifier in registered:
                u.UnregisterHotKey(None, identifier)

    def poll(self):
        if self.registered or self.record_registered:
            while not self.messages.empty():
                kind, key = self.messages.get()
                if kind == "error":
                    self.preview.status.set(key)
                    continue
                if key == 28:
                    self.preview.toggle()
                elif key == 27 and not self.preview.busy and self.preview.mode.get() == "Dictation":
                    target = u.GetForegroundWindow()
                    pid = W.DWORD()
                    u.GetWindowThreadProcessId(target, C.byref(pid))
                    text = self.preview.text.get("1.0", "end-1c").strip()
                    if text and target and pid.value != os.getpid():
                        self.pending = (target, text, time.monotonic())
            if self.pending:
                target, text, started = self.pending
                held = any(u.GetAsyncKeyState(key) & 0x8000 for key in (0x10, 0x11, 0x12, 0x56, 0x5B, 0x5C))
                if target != u.GetForegroundWindow() or time.monotonic() - started > 3:
                    self.pending = None
                    self.preview.status.set("Insertion cancelled because focus changed or keys stayed held.")
                elif not held:
                    self.pending = None
                    self.root.clipboard_clear()
                    self.root.clipboard_append(text)
                    events = (Input * 4)()
                    for event, vk, flags in zip(events, (0x11, 0x56, 0x56, 0x11), (0, 0, 2, 2)):
                        event.type = 1
                        event.payload.keyboard = Keyboard(vk, 0, flags, 0, 0)
                    if target != u.GetForegroundWindow():
                        self.preview.status.set("Insertion cancelled. Text is on the clipboard.")
                        self.root.after(50, self.poll)
                        return
                    count = u.SendInput(len(events), events, C.sizeof(Input))
                    self.preview.status.set("Text pasted. A copy is on your clipboard." if count == len(events)
                                            else "Insertion incomplete. Check the destination before retrying.")
        self.root.after(50, self.poll)

    def close(self):
        self.stopped.set()
        self.registered = False
        self.record_registered = False
