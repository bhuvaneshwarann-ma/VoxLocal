"""Small explicit set of local Windows actions."""
import os
from pathlib import Path
import re
import subprocess

COMMANDS = {
    "open notepad": "notepad.exe",
    "open calculator": "calc.exe",
    "open paint": "mspaint.exe",
    "open file explorer": "explorer.exe",
}


def parse_action(text):
    normalized = re.sub(r"[.!?]+$", "", text.strip().lower())
    return normalized if normalized in COMMANDS else None


def execute_action(command):
    if command not in COMMANDS:
        raise ValueError("Choose one of the supported commands.")
    executable = Path(os.environ["SystemRoot"]) / "System32" / COMMANDS[command]
    if command == "open file explorer":
        executable = Path(os.environ["SystemRoot"]) / "explorer.exe"
    subprocess.Popen([str(executable)])
