"""Start the installed VoxLocal demo on this Windows laptop."""
import http.client
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
import threading

ROOT = Path(__file__).resolve().parent


def local_models():
    connection = http.client.HTTPConnection("127.0.0.1", 11434, timeout=2)
    try:
        connection.request("GET", "/api/tags")
        response = connection.getresponse()
        if response.status != 200:
            raise OSError("Local model service is unavailable.")
        return [item["name"] for item in json.loads(response.read()).get("models", [])]
    finally:
        connection.close()


def main():
    if not shutil.which("node"):
        raise SystemExit("Node.js is unavailable. Open the project in Antigravity to check your installation.")
    required = [
        "models/whisper-small.en/onnx/encoder_model_quantized.onnx",
        "models/whisper-small.en/onnx/decoder_model_merged_quantized.onnx",
        "tools/local-asr/speech_service.mjs",
    ]
    for name in required:
        if not (ROOT / name).is_file():
            raise SystemExit(f"Missing installed component: {name}")
    def prepare_grammar():
        try:
            models = local_models()
        except (OSError, ValueError, http.client.HTTPException):
            ollama = shutil.which("ollama")
            if ollama:
                environment = os.environ.copy()
                environment["OLLAMA_HOST"] = "127.0.0.1:11434"
                try:
                    subprocess.Popen([ollama, "serve"], env=environment,
                                     creationflags=subprocess.CREATE_NO_WINDOW,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                except OSError:
                    pass
            models = []
            for _ in range(3):
                time.sleep(0.5)
                try:
                    models = local_models()
                    break
                except (OSError, ValueError, http.client.HTTPException):
                    pass
        if "qwen2.5:1.5b" not in models:
            print("Grammar unavailable. Recording and original transcripts are available.")
    threading.Thread(target=prepare_grammar, daemon=True).start()
    import tkinter as tk
    from voice_preview import Preview
    root = tk.Tk()
    Preview(root)
    root.mainloop()


if __name__ == "__main__":
    main()
