"""VoxLocal desktop application."""
import json
import queue
import threading
import time
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog

from app_insertion import AppInsertion
from desktop_shell import build_workspace, FloatingBar, History
from record_mic import record_clip
from transcribe_english import transcribe
from local_grammar import suggest
from weekday_cleanup import clean_dictation
from voice_actions import parse_action, execute_action

ROOT = Path(__file__).resolve().parent


class Preview:
    def __init__(self, root):
        self.root = root
        self.events = queue.Queue()
        self.stop = threading.Event()
        self.busy = False
        self.phase = "idle"
        self.closing = False
        self.selection = None
        self.original = ""
        self.last_clip = None
        self.action = None
        self.mode = tk.StringVar(value="Dictation")
        self.auto_grammar = tk.BooleanVar(value=True)
        try:
            saved = json.loads((ROOT / "preferences.json").read_text())
            self.auto_grammar.set(bool(saved.get("auto_grammar", True)))
        except (OSError, ValueError):
            pass

        self.history = History(ROOT / "history.sqlite3")
        self.history_rows = []
        build_workspace(self)
        self.floating = FloatingBar(self)
        self.insertion = AppInsertion(root, self)
        root.protocol("WM_DELETE_WINDOW", self.hide_main)
        root.bind("<Destroy>", lambda event: self.history.close() if event.widget is root else None)
        root.after(60, self.poll)

    def show_page(self, name):
        if name != "Dictation" and self.busy:
            self.status.set("Finish this recording before changing pages.")
            return
        for label, button in getattr(self, "nav_buttons", {}).items():
            button.configure(bg="#deded2" if label == name else "#eeeee6")
        for page in self.pages.values():
            page.pack_forget()
        self.pages[name].pack(fill="both", expand=True)
        if name == "History":
            self.history_rows = self.history.items()
            self.history_list.delete(0, "end")
            for _, created, _, final in self.history_rows:
                self.history_list.insert("end", f"{created.replace('T', '  ')}   {final[:70]}")
            if not self.history_rows:
                self.history_list.insert("end", "Your completed dictations will appear here.")

    def show_main(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        self.show_page("Dictation")

    def hide_main(self):
        self.root.withdraw()

    def open_history(self):
        selection = self.history_list.curselection()
        if selection and selection[0] < len(self.history_rows):
            _, _, self.original, final = self.history_rows[selection[0]]
            self.put_text(final)
            self.action = None
            self.action_button.configure(state="disabled")
            self.show_page("Dictation")
            self.status.set("Saved transcript opened.")

    def save_preferences(self):
        try:
            destination = ROOT / "preferences.json"
            temporary = destination.with_suffix(".tmp")
            temporary.write_text(json.dumps({"auto_grammar": self.auto_grammar.get()}))
            temporary.replace(destination)
        except OSError as error:
            self.status.set(f"Could not save preference: {error}")

    def mode_changed(self, _event=None):
        self.action = None
        self.action_button.configure(state="disabled")
        if self.mode.get() == "Voice actions":
            self.status.set("Say: open Notepad, open Calculator, open Paint, or open File Explorer.")
        else:
            self.status.set("Ready to dictate in English.")

    def set_busy(self, busy):
        self.busy = busy
        for button in (self.redo, self.copy, self.save, self.restore, self.grammar_button):
            button.configure(state="disabled" if busy else "normal")
        self.mode_box.configure(state="disabled" if busy else "readonly")
        self.grammar_check.configure(state="disabled" if busy else "normal")
        self.text.configure(state="disabled" if busy else "normal")
        if busy:
            self.action_button.configure(state="disabled")
        else:
            self.action_button.configure(state="normal" if self.action else "disabled")

    def put_text(self, value):
        self.text.configure(state="normal")
        self.text.replace("1.0", "end-1c", value)
        if self.busy:
            self.text.configure(state="disabled")

    def toggle(self):
        if self.busy:
            if self.phase in {"opening", "recording"}:
                self.stop.set()
                self.phase = "processing"
                self.button.configure(state="disabled")
                self.status.set("Transcribing locally…")
            return
        self.action = None
        self.set_busy(True)
        self.phase = "opening"
        self.stop.clear()
        self.button.configure(text="Stop", state="normal")
        self.status.set("Opening microphone. Wait for Speak now.")
        action_mode = self.mode.get() == "Voice actions"
        use_grammar = self.auto_grammar.get() and not action_mode and self.selection is None
        threading.Thread(target=self.capture, args=(action_mode, use_grammar), daemon=True).start()

    def capture(self, action_mode, use_grammar):
        start = time.perf_counter()
        try:
            clip = record_clip(lambda: self.events.put(("ready", None)), self.stop.is_set,
                               on_level=lambda level: self.events.put(("level", level)))
            if self.closing:
                self.events.put(("closed", None))
                return
            if not clip:
                raise ValueError("No audio captured. Try recording again.")
            self.last_clip = clip
            raw = transcribe(clip).strip()
            if not raw:
                raise ValueError("No speech recognized. Try again.")
            result = raw if action_mode else clean_dictation(raw)
            note = "Transcript ready."
            if use_grammar:
                self.events.put(("cleaning", result))
                try:
                    result = suggest(result).strip() or result
                    note = "Grammar applied. Review dates, names and numbers."
                except Exception:
                    note = "Grammar unavailable. Original transcript kept."
            self.events.put(("result", (raw, result, note, time.perf_counter() - start, action_mode)))
        except (Exception, SystemExit) as error:
            self.events.put(("error", str(error)))

    def poll(self):
        while not self.events.empty():
            kind, value = self.events.get()
            if self.closing:
                if kind in {"closed", "result", "error", "grammar"}:
                    self.root.destroy()
                    return
                continue
            if kind == "level":
                self.floating.levels.append(value)
                continue
            if kind == "ready":
                if not self.stop.is_set():
                    self.phase = "recording"
                    self.status.set("Speak now. Press Stop or Ctrl+Alt+R when finished.")

                continue
            if kind == "cleaning":
                self.phase = "processing"
                self.button.configure(state="disabled")
                self.put_text(value)
                self.status.set("Improving grammar on your laptop…")
                continue
            self.phase = "idle"
            self.set_busy(False)
            self.button.configure(text="Record again", state="normal")
            if kind == "result":
                raw, result, note, elapsed, action_mode = value
                span, self.selection = self.selection, None
                if span:
                    replacement = simpledialog.askstring("Review replacement", "Replace selected words with:",
                                                          initialvalue=result, parent=self.root)
                    if replacement and replacement.strip():
                        self.text.replace(*span, replacement.strip())
                    self.status.set("Replacement reviewed.")
                    continue
                self.original = raw
                self.put_text(result)
                if not action_mode:
                    try:
                        self.history.add(raw, result)
                    except Exception as error:
                        note += f" History could not be saved: {error}"
                self.status.set(f"{note} Total including recording: {elapsed:.1f} s")
                if action_mode:
                    self.action = parse_action(result)
                    self.action_button.configure(state="normal" if self.action else "disabled")
                    self.status.set(f"Ready to run: {self.action}" if self.action else
                                    "Unknown action. Say open Notepad, Calculator, Paint or File Explorer.")
            elif kind == "grammar":
                self.original = self.text.get("1.0", "end-1c")
                self.put_text(value)
                self.status.set("Grammar applied. Restore transcript reverses this edit.")
            else:
                self.selection = None
                self.status.set(f"Could not finish: {value}")
        self.root.after(60, self.poll)

    def redo_selection(self):
        if self.mode.get() != "Dictation":
            return
        span = self.text.tag_ranges("sel")
        if not span:
            self.status.set("Highlight the words to replace first.")
            return
        self.selection = tuple(map(str, span))
        self.toggle()

    def grammar(self):
        original = self.text.get("1.0", "end-1c").strip()
        if self.busy or not original or self.mode.get() != "Dictation":
            return
        self.set_busy(True)
        self.phase = "processing"
        self.button.configure(state="disabled")
        self.status.set("Improving grammar locally…")
        def work():
            try:
                self.events.put(("grammar", suggest(original)))
            except Exception as error:
                self.events.put(("error", str(error)))
        threading.Thread(target=work, daemon=True).start()

    def restore_original(self):
        if self.original and not self.busy:
            self.put_text(self.original)
            self.status.set("Original transcript restored.")

    def copy_text(self):
        value = self.text.get("1.0", "end-1c").strip()
        if value:
            self.root.clipboard_clear()
            self.root.clipboard_append(value)
            self.status.set("Copied.")

    def save_text(self):
        filename = filedialog.asksaveasfilename(parent=self.root, defaultextension=".txt",
                                               filetypes=[("Text document", "*.txt")])
        if filename:
            try:
                Path(filename).write_text(self.text.get("1.0", "end-1c"), encoding="utf-8")
                self.status.set("Text saved.")
            except OSError as error:
                self.status.set(str(error))

    def run_action(self):
        if self.busy or not self.action:
            return
        if messagebox.askyesno("Run voice action", f"Run {self.action}?", parent=self.root):
            try:
                execute_action(self.action)
                self.status.set(f"Opened: {self.action.removeprefix('open ')}")
                self.action = None
                self.action_button.configure(state="disabled")
            except OSError as error:
                self.status.set(str(error))

    def close(self):
        self.insertion.close()
        self.floating.window.destroy()
        self.closing = True
        self.stop.set()
        if self.busy:
            self.status.set("Closing…")
            self.button.configure(state="disabled")
        else:
            self.root.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    Preview(window)
    window.mainloop()
