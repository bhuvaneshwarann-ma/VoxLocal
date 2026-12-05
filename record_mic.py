"""Press Enter to start recording, then Enter again to finish the WAV."""

from datetime import datetime
from pathlib import Path
from threading import Event, Thread
from array import array
import math
import wave
import winsound

import sounddevice as sd


def wait_for_stop(stop):
    try:
        input("Speak now. Press Enter to stop and save. ")
    except EOFError:
        pass
    finally:
        stop.set()


def record_clip(on_start, should_stop, on_level=None):
    mic = sd.query_devices(kind="input")
    rate = int(mic["default_samplerate"])
    print(f"Input: {mic['name']} | {rate:,} samples per second")

    folder = Path(__file__).resolve().parent / "recordings"
    folder.mkdir(exist_ok=True)
    clip = folder / datetime.now().strftime("voxlocal-%Y%m%d-%H%M%S-%f.wav")
    pending = clip.with_suffix(".partial")
    dropped = False
    frames = 0
    try:
        with wave.open(str(pending), "wb") as wav:
            wav.setparams((1, 2, rate, 0, "NONE", "not compressed"))
            with sd.RawInputStream(channels=1, dtype="int16", samplerate=rate) as stream:
                ready = False
                # Write about 50 ms at a time, so recording can stop promptly.
                while not should_stop():
                    audio, overflow = stream.read(max(1, rate // 20))
                    wav.writeframesraw(audio)
                    frames += len(audio) // 2
                    dropped |= overflow
                    if on_level is not None:
                        samples = array("h", bytes(audio))
                        rms = math.sqrt(sum(sample * sample for sample in samples) / max(1, len(samples)))
                        on_level(min(1.0, rms / 32768 * 10))
                    # Keep the startup audio and cue speech only after 0.75 s of capture.
                    if not ready and frames >= rate * 0.75:
                        ready = True
                        on_start()
        if not frames:
            print("No audio captured. Start a new recording when ready.")
            return
        pending.rename(clip)
    finally:
        pending.unlink(missing_ok=True)

    print(f"Saved {frames / rate:.1f} seconds: {clip}")
    if dropped:
        print("Windows dropped some audio. Listen for gaps during playback.")
    return clip


def main():
    input("Press Enter to start recording. ")
    stop = Event()
    listener = Thread(target=wait_for_stop, args=(stop,), daemon=True)
    clip = record_clip(listener.start, stop.is_set)
    if clip is not None:
        print("Playing your clip...")
        winsound.PlaySound(str(clip), winsound.SND_FILENAME)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit("Stopped.")
    except sd.PortAudioError as error:
        raise SystemExit(f"Microphone error: {error}\nCheck your input in Settings > System > Sound.")

