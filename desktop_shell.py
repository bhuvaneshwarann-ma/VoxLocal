"""VoxLocal's review workspace and floating microphone controls."""
from collections import deque
from datetime import datetime
import math
import sqlite3
import time
import tkinter as tk
from tkinter import ttk
from app_support import APPS, open_app

BG = "#faf9f6"
INK = "#242520"
MUTED = "#77786e"
ACCENT = "#c45036"


class History:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS transcripts (id INTEGER PRIMARY KEY, created TEXT, original TEXT, final TEXT)")
        self.db.commit()

    def add(self, original, final):
        with self.db:
            self.db.execute("INSERT INTO transcripts(created, original, final) VALUES(?,?,?)",
                            (datetime.now().isoformat(timespec="seconds"), original, final))

    def items(self):
        return self.db.execute("SELECT id,created,original,final FROM transcripts ORDER BY id DESC LIMIT 100").fetchall()

    def close(self):
        self.db.close()


class FloatingBar:
    def __init__(self, app):
        self.app = app
        self.window = tk.Toplevel(app.root)
        self.window.title("VoxLocal microphone")
        self.window.overrideredirect(True)
        self.window.attributes("-topmost", True)
        self.window.attributes("-toolwindow", True)
        self.window.configure(bg="#ff00ff")
        self.window.attributes("-transparentcolor", "#ff00ff")
        x = (app.root.winfo_screenwidth() - 360) // 2
        y = app.root.winfo_screenheight() - 155
        self.window.geometry(f"360x74+{x}+{y}")
        self.canvas = tk.Canvas(self.window, width=360, height=74, highlightthickness=0, bg="#ff00ff")
        self.canvas.pack()
        self.levels = deque([0.0] * 16, maxlen=16)
        self.anchor = None
        self.started = None
        self.canvas.bind("<ButtonPress-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.drag)
        menu = tk.Menu(self.window, tearoff=False)
        menu.add_command(label="Open VoxLocal", command=app.show_main)
        menu.add_command(label="Quit VoxLocal", command=app.close)
        self.canvas.bind("<Button-3>", lambda event: menu.tk_popup(event.x_root, event.y_root))
        self.tick()

    def press(self, event):
        self.anchor = None
        if event.x < 53 or 270 <= event.x < 307:
            self.app.toggle()
        elif event.x >= 307:
            self.app.show_main()
        else:
            self.anchor = (event.x_root - self.window.winfo_x(), event.y_root - self.window.winfo_y())

    def drag(self, event):
        if self.anchor and 53 <= event.x < 270:
            x = max(0, min(self.window.winfo_screenwidth() - 360, event.x_root - self.anchor[0]))
            y = max(0, min(self.window.winfo_screenheight() - 74, event.y_root - self.anchor[1]))
            self.window.geometry(f"+{x}+{y}")

    def tick(self):
        if self.app.closing:
            return
        main_focused = self.app.root.state() != "withdrawn" and self.app.root.focus_displayof() is not None
        if main_focused and not self.app.busy:
            self.window.withdraw()
        else:
            self.window.deiconify()
        c = self.canvas
        c.delete("all")
        c.create_polygon(30, 4, 330, 4, 356, 4, 356, 30, 356, 48, 356, 70,
                         330, 70, 30, 70, 4, 70, 4, 48, 4, 30, 4, 4,
                         smooth=True, fill="#242624")
        phase = self.app.phase
        recording = phase == "recording"
        if recording and self.started is None:
            self.started = time.monotonic()
        if not recording:
            self.started = None
        color = "#ff977b" if recording else "#f4e9d7"
        c.create_oval(17, 19, 51, 53, fill="#42453e", outline="")
        if self.app.busy:
            c.create_rectangle(29, 30, 39, 40, fill=color, outline="")
        else:
            c.create_line(31, 28, 31, 38, fill=color, width=5, capstyle="round")
            c.create_arc(24, 27, 38, 43, start=180, extent=180, style="arc", outline=color, width=2)
            c.create_line(31, 43, 31, 47, fill=color, width=2)
        labels = {"idle": "Ready to dictate", "opening": "Getting ready", "recording": "Listening",
                  "processing": "Processing"}
        label = labels.get(phase, "Ready")
        if recording:
            seconds = int(time.monotonic() - self.started)
            label += f"  {seconds // 60}:{seconds % 60:02}"
        c.create_text(67, 25, text=label, anchor="w", fill="#ffffff", font=("Segoe UI", 10, "bold"))
        if recording:
            for i, level in enumerate(self.levels):
                height = 3 + min(19, level * 20)
                x = 68 + i * 9
                c.create_line(x, 49 - height / 2, x, 49 + height / 2,
                              fill="#ff977b", width=3, capstyle="round")
        elif self.app.busy:
            for i in range(3):
                bright = int(time.monotonic() * 3) % 3 == i
                c.create_oval(69 + i * 12, 44, 74 + i * 12, 49,
                              fill="#f4e9d7" if bright else "#77796f", outline="")
        else:
            c.create_text(67, 48, text="Ctrl + Alt + R", anchor="w", fill="#b3b7a9", font=("Segoe UI", 9))
        c.create_text(288, 37, text="■" if self.app.busy else "●", fill=color, font=("Segoe UI", 14))
        c.create_line(307, 22, 307, 51, fill="#494c44")
        c.create_text(330, 37, text="↗", fill="#ffffff", font=("Segoe UI", 17))
        self.window.after(75, self.tick)


def build_workspace(app):
    root = app.root
    root.title("VoxLocal")
    root.geometry("980x730")
    root.minsize(880, 650)
    root.configure(bg=BG)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TButton", font=("Segoe UI", 10), padding=(13, 9),
                    background="#ecebe4", foreground=INK, borderwidth=0)
    style.map("TButton", background=[("active", "#e3e2d9")], foreground=[("disabled", "#a6a69e")])
    style.configure("Accent.TButton", background=ACCENT, foreground="white")
    style.map("Accent.TButton", background=[("active", "#ad402b")], foreground=[("disabled", "#e0b4a6")])
    style.configure("TCheckbutton", background=BG, foreground=INK, font=("Segoe UI", 10))
    style.configure("TCombobox", padding=7, font=("Segoe UI", 10))

    sidebar = tk.Frame(root, bg="#eeeee6", width=185)
    sidebar.pack(side="left", fill="y")
    sidebar.pack_propagate(False)
    tk.Label(sidebar, text="VoxLocal", font=("Segoe UI", 21, "bold"), bg="#eeeee6", fg=INK).pack(anchor="w", padx=23, pady=(30, 5))
    tk.Label(sidebar, text="VOICE WORKSPACE", font=("Segoe UI", 8), bg="#eeeee6", fg=MUTED).pack(anchor="w", padx=24, pady=(0, 32))
    app.pages = {}
    app.nav_buttons = {}
    body = tk.Frame(root, bg=BG)
    body.pack(side="left", fill="both", expand=True)
    for name in ("Dictation", "History", "Apps", "Settings"):
        page = tk.Frame(body, bg=BG, padx=30, pady=28)
        app.pages[name] = page
        nav = tk.Button(sidebar, text=name, command=lambda value=name: app.show_page(value),
                  anchor="w", font=("Segoe UI", 11), bg="#eeeee6", fg=INK, activebackground="#dfdfd4",
                  relief="flat", bd=0, padx=24, pady=13)
        nav.pack(fill="x")
        app.nav_buttons[name] = nav
    tk.Button(sidebar, text="Float recorder  ↘", command=app.hide_main, anchor="w", bg="#eeeee6",
              fg=INK, relief="flat", font=("Segoe UI", 10), padx=24, pady=13).pack(side="bottom", fill="x", pady=20)
    tk.Label(sidebar, text="●  Runs on this laptop", font=("Segoe UI", 9), fg="#58714c",
             bg="#eeeee6").pack(side="bottom", anchor="w", padx=24)

    page = app.pages["Dictation"]
    tk.Label(page, text="Speak your mind.", font=("Segoe UI", 27, "bold"), fg=INK, bg=BG).pack(anchor="w")
    tk.Label(page, text="Record, refine, and bring your words into any app.", font=("Segoe UI", 11),
             fg=MUTED, bg=BG).pack(anchor="w", pady=(6, 22))
    controls = tk.Frame(page, bg=BG)
    controls.pack(fill="x")
    app.mode_box = ttk.Combobox(controls, textvariable=app.mode, values=["Dictation", "Voice actions"], state="readonly", width=16)
    app.mode_box.pack(side="left")
    app.mode_box.bind("<<ComboboxSelected>>", app.mode_changed)
    app.grammar_check = ttk.Checkbutton(controls, text="Automatic grammar", variable=app.auto_grammar, command=app.save_preferences)
    app.grammar_check.pack(side="left", padx=15)
    app.status = tk.StringVar(value="Ready when you are. Click Record or press Ctrl+Alt+R.")
    tk.Label(page, textvariable=app.status, font=("Segoe UI", 10), fg=MUTED, bg=BG,
             wraplength=600, justify="left", anchor="w").pack(fill="x", pady=(20, 10))
    card = tk.Frame(page, bg="white", highlightbackground="#e3e2d9", highlightthickness=1)
    card.pack(fill="both", expand=True)
    tk.Label(card, text="YOUR TRANSCRIPT", font=("Segoe UI", 8, "bold"), bg="white", fg=MUTED).pack(anchor="w", padx=18, pady=(17, 0))
    app.text = tk.Text(card, exportselection=False, height=7, wrap="word", font=("Segoe UI", 15),
                       bg="white", fg=INK, insertbackground=ACCENT, selectbackground="#eed8c6",
                       padx=18, pady=15, undo=True, relief="flat", borderwidth=0)
    app.text.pack(fill="both", expand=True)
    row = tk.Frame(page, bg=BG)
    row.pack(fill="x", pady=14)
    app.button = ttk.Button(row, text="Record", command=app.toggle, style="Accent.TButton")
    app.button.pack(side="left")
    app.redo = ttk.Button(row, text="Redo selection", command=app.redo_selection)
    app.redo.pack(side="left", padx=8)
    app.copy = ttk.Button(row, text="Copy text", command=app.copy_text)
    app.copy.pack(side="right")
    app.save = ttk.Button(row, text="Save", command=app.save_text)
    app.save.pack(side="right", padx=8)
    tools = tk.Frame(page, bg=BG)
    tools.pack(fill="x")
    app.restore = ttk.Button(tools, text="Restore original", command=app.restore_original)
    app.restore.pack(side="left")
    app.grammar_button = ttk.Button(tools, text="Improve grammar", command=app.grammar)
    app.grammar_button.pack(side="left", padx=8)
    app.action_button = ttk.Button(tools, text="Run action", command=app.run_action, state="disabled")
    app.action_button.pack(side="right")
    tk.Label(page, text="Insert reviewed text   ·   Click a text field, then Ctrl + Alt + V",
             font=("Segoe UI", 9), fg=MUTED, bg=BG, wraplength=600).pack(anchor="w", pady=(18, 0))

    page = app.pages["History"]
    tk.Label(page, text="Your recent words.", font=("Segoe UI", 26, "bold"), fg=INK, bg=BG).pack(anchor="w")
    tk.Label(page, text="Saved on this laptop. Select a transcript to review it.", fg=MUTED, bg=BG,
             font=("Segoe UI", 11)).pack(anchor="w", pady=(8, 20))
    app.history_list = tk.Listbox(page, font=("Segoe UI", 12), bg="white", fg=INK, relief="flat",
                                 selectbackground="#eed8c6", selectforeground=INK, activestyle="none",
                                 exportselection=False, borderwidth=12)
    app.history_list.pack(fill="both", expand=True)
    ttk.Button(page, text="Open selected transcript", command=app.open_history).pack(anchor="w", pady=15)

    page = app.pages["Apps"]
    tk.Label(page, text="Bring your words anywhere.", font=("Segoe UI", 25, "bold"), fg=INK, bg=BG).pack(anchor="w")
    tk.Label(page, text="Review in VoxLocal. Click an app's typing area, then Ctrl + Alt + V.",
             font=("Segoe UI", 10), fg=MUTED, bg=BG, wraplength=590, justify="left").pack(anchor="w", pady=(10, 20))
    def launch(name):
        try:
            open_app(name)
        except OSError as error:
            app.status.set(f"Could not open {name}: {error}")
            from tkinter import messagebox
            messagebox.showerror("Open application", str(error), parent=root)
    for name, (_, detail) in APPS.items():
        row = tk.Frame(page, bg="white", padx=18, pady=14, highlightbackground="#e3e2d9", highlightthickness=1)
        row.pack(fill="x", pady=5)
        ttk.Button(row, text="Open " + name, command=lambda value=name: launch(value)).pack(side="right")
        tk.Label(row, text=name, font=("Segoe UI", 13, "bold"), fg=INK, bg="white").pack(anchor="w")
        tk.Label(row, text=detail, font=("Segoe UI", 9), fg=MUTED, bg="white").pack(anchor="w", pady=(5, 0))
    tk.Label(page, text="Notepad insertion was verified. App accounts and sending controls are managed by each app.",
             font=("Segoe UI", 10), fg=MUTED, bg=BG, wraplength=580, justify="left").pack(anchor="w", pady=18)

    page = app.pages["Settings"]
    tk.Label(page, text="Make room for your voice.", font=("Segoe UI", 24, "bold"), fg=INK, bg=BG).pack(anchor="w", pady=(0, 24))
    for title, description in (
        ("Record anywhere", "Ctrl + Alt + R starts and stops the microphone."),
        ("Insert reviewed text", "Ctrl + Alt + V pastes into your chosen text field."),
        ("Floating recorder", "Drag its middle to move it. Click the arrow to reopen this window."),
        ("Local processing", "Whisper Small English transcribes audio. Qwen provides optional grammar edits."),
        ("Saved data", "Audio stays in recordings. Transcript history stays in history.sqlite3."),
    ):
        tk.Label(page, text=title, font=("Segoe UI", 12, "bold"), fg=INK, bg=BG).pack(anchor="w", pady=(13, 4))
        tk.Label(page, text=description, font=("Segoe UI", 10), fg=MUTED, bg=BG, wraplength=580, justify="left").pack(anchor="w")
    ttk.Button(page, text="Quit VoxLocal", command=app.close).pack(anchor="w", pady=28)
    app.show_page("Dictation")
