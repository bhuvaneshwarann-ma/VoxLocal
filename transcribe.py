"""Transcribe the newest VoxLocal recording, or a WAV supplied on the command line."""

import argparse
from pathlib import Path
import time
import wave

import numpy as np
import soxr
from pywhispercpp.model import Model

PROJECT = Path(__file__).resolve().parent
MODEL = PROJECT / "models/ggml-base-q5_1.bin"


def prepare_audio(source):
    with wave.open(str(source), "rb") as wav:
        if wav.getsampwidth() != 2 or wav.getnchannels() != 1:
            raise ValueError("Choose a mono, 16-bit WAV from the VoxLocal recorder.")
        rate = wav.getframerate()
        samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
    if not len(samples):
        raise ValueError("The WAV is empty. Record a new clip.")
    samples = samples.astype(np.float32) / 32768.0
    if rate != 16000:
        samples = soxr.resample(samples, rate, 16000)
    return samples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clip", type=Path, nargs="?")
    parser.add_argument("--language", choices=["en", "ta", "auto"], default="en")
    args = parser.parse_args()
    clip = args.clip
    if clip is None:
        clips = (PROJECT / "recordings").glob("*.wav")
        clip = max(clips, key=lambda path: path.stat().st_mtime_ns, default=None)
    if clip is None:
        raise SystemExit("Record a clip with Ctrl+Shift+B first, then run this task again.")

    print(f"Transcribing {clip.name} on the CPU...", flush=True)
    start = time.perf_counter()
    audio = prepare_audio(clip)
    if not MODEL.is_file():
        raise SystemExit(f"Missing local model: {MODEL}")
    model = Model(str(MODEL), context_params={"use_gpu": False}, n_threads=4,
                  redirect_whispercpp_logs_to=None, print_realtime=False)
    segments = model.transcribe(audio, language=args.language)
    transcript = " ".join(segment.text.strip() for segment in segments).strip()
    print(transcript or "(No speech recognized.)")
    print(f"Elapsed including audio conversion and model loading: {time.perf_counter() - start:.2f} s")


if __name__ == "__main__":
    try:
        main()
    except (OSError, wave.Error, ValueError) as error:
        raise SystemExit(str(error))
