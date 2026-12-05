"""Transcribe the newest VoxLocal WAV, or pass the path to a specific clip."""
from pathlib import Path
import os
import sys
import time
import wave

import numpy as np
import soxr
from speech_runtime import runtime
from weekday_cleanup import clean_dictation

ROOT = Path(__file__).resolve().parent


def main():
    if len(sys.argv) > 1:
        clip = Path(sys.argv[1])
    else:
        clip = max((ROOT / "recordings").glob("*.wav"),
                   key=lambda p: p.stat().st_mtime_ns, default=None)
    if clip is None:
        raise SystemExit("Record a sentence with Ctrl+Shift+B first.")
    start = time.perf_counter()
    text = clean_dictation(transcribe(clip))
    print("Final text:", text or "(No speech recognized.)")
    print(f"Time including model loading: {time.perf_counter() - start:.2f} seconds")


def transcribe(clip):
    model_name = "Medium" if os.environ.get("VOXLOCAL_MODEL") == "medium" else "Small"
    print(f"Transcribing {clip.name} with local Whisper {model_name} (English)...", flush=True)
    with wave.open(str(clip), "rb") as wav:
        if wav.getsampwidth() != 2 or wav.getnchannels() != 1:
            raise SystemExit("Choose a mono, 16-bit WAV from the VoxLocal recorder.")
        rate = wav.getframerate()
        pcm = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
    if not pcm.size:
        raise SystemExit("The WAV contains no audio.")
    audio = pcm.astype(np.float32) / 32768.0
    if rate != 16000:
        audio = soxr.resample(audio, rate, 16000)
    text = runtime.recognize(audio)
    return "" if text == "(No speech recognized.)" else text


if __name__ == "__main__":
    main()

