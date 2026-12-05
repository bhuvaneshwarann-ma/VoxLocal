"""Keep the offline Whisper worker loaded for repeated recordings."""
import atexit
import base64
import json
import queue
import subprocess
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class SpeechRuntime:
    def __init__(self):
        self.process = None
        self.lock = threading.Lock()
        self.replies = queue.Queue()

    def start(self):
        if self.process is not None and self.process.poll() is None:
            return
        replies = queue.Queue()
        self.replies = replies
        log = open(ROOT / "speech-errors.log", "a", encoding="utf-8")
        try:
            self.process = subprocess.Popen(
                ["node", str(ROOT / "tools/local-asr/speech_service.mjs")],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log,
                text=True, encoding="utf-8", bufsize=1,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        finally:
            log.close()
        process = self.process
        def read():
            try:
                for line in process.stdout:
                    try:
                        replies.put(json.loads(line))
                    except ValueError:
                        continue
            finally:
                replies.put({"error": "Speech engine exited. Try recording again."})
        threading.Thread(target=read, daemon=True).start()

    def recognize(self, audio):
        with self.lock:
            self.start()
            try:
                request = json.dumps({"audio": base64.b64encode(audio.tobytes()).decode("ascii")})
                self.process.stdin.write(request + "\n")
                self.process.stdin.flush()
                result = self.replies.get(timeout=180)
                if "error" in result:
                    raise RuntimeError(result["error"])
                return result["text"]
            except Exception:
                self.close()
                raise

    def close(self):
        process, self.process = self.process, None
        if process is not None:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            if process.stdin:
                process.stdin.close()
            if process.stdout:
                process.stdout.close()


runtime = SpeechRuntime()
atexit.register(runtime.close)
