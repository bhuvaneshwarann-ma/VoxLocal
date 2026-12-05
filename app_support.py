"""Launch local applications that can receive reviewed dictation."""
import os
from pathlib import Path

APPS = {
    "Word": ("Microsoft.Office.WINWORD.EXE.15", "Paste enabled · live check pending"),
    "Browser": (None, "Paste enabled · local input-test page"),
    "WhatsApp": ("5319275A.WhatsAppDesktop_cv1g1gvanyjgm!App", "Paste enabled · testing skipped by request"),
    "Teams": ("MSTeams_8wekyb3d8bbwe!MSTeams", "Paste enabled · compose-field check pending"),
}


def open_app(name):
    identifier = APPS[name][0]
    if name == "Browser":
        os.startfile(str(Path(__file__).resolve().parent / "app_input_test.html"))
    else:
        os.startfile("shell:AppsFolder\\" + identifier)
