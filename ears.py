"""Ears: record the microphone and turn speech into text with whisper.cpp."""

import os
import subprocess
import sys
import threading

import numpy as np
import sounddevice as sd
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
WHISPER_BIN = os.environ.get("WHISPER_BIN", "whisper-cli")
WHISPER_MODEL = os.environ.get("WHISPER_MODEL", os.path.join(HERE, "models", "ggml-base.en.bin"))
THREADS = str(os.cpu_count() or 4)

RATE = 16000  # Whisper wants 16 kHz, one channel
INPUT_WAV = os.path.join(HERE, "input.wav")


def record(seconds: float | None = None) -> str:
    """Record the mic into input.wav and return its path.

    With `seconds` (as in the video, e.g. 5) it records for that long.
    Without, it records until you press Enter again (push-to-talk).
    """
    if seconds:
        audio = sd.rec(int(seconds * RATE), samplerate=RATE, channels=1, dtype="float32")
        sd.wait()
    else:
        chunks: list[np.ndarray] = []
        stop = threading.Event()
        with sd.InputStream(samplerate=RATE, channels=1, dtype="float32",
                            callback=lambda data, *_: chunks.append(data.copy())):
            threading.Thread(target=lambda: (input("Listening... press Enter to stop"), stop.set()),
                             daemon=True).start()
            stop.wait()
        audio = np.concatenate(chunks) if chunks else np.zeros((0, 1), dtype="float32")
    sf.write(INPUT_WAV, audio, RATE)
    return INPUT_WAV


def transcribe(path: str) -> str:
    """Run whisper-cli on an audio file and return only the words."""
    out = subprocess.run(
        [WHISPER_BIN, "-m", WHISPER_MODEL, "-f", path, "-nt", "-np", "-t", THREADS],
        capture_output=True, text=True, check=True,
    )
    return out.stdout.strip()


if __name__ == "__main__":
    # Test: uv run ears.py some.wav   (or no argument to record 5 seconds)
    print(transcribe(sys.argv[1] if len(sys.argv) > 1 else record(5)))
