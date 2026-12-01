"""Ears: record the microphone and turn speech into text with whisper.cpp."""

import os
import subprocess
import sys

import numpy as np
import sounddevice as sd
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
WHISPER_BIN = os.environ.get("WHISPER_BIN", "whisper-cli")
WHISPER_MODEL = os.environ.get("WHISPER_MODEL", os.path.join(HERE, "models", "ggml-base.en.bin"))
THREADS = str(os.cpu_count() or 4)

RATE = 16000  # Whisper wants 16 kHz, one channel
INPUT_WAV = os.path.join(HERE, "input.wav")


def flush_keys() -> None:
    """Throw away any Enter presses typed while JARVIS was busy thinking or talking."""
    try:
        import termios
        termios.tcflush(sys.stdin, termios.TCIFLUSH)
    except Exception:  # not a terminal (or Windows): nothing to flush
        pass


def record(seconds: float | None = None) -> str:
    """Record the mic into input.wav and return its path.

    Push-to-talk (default): press Enter to start, talk, press Enter to stop.
    With `seconds` (as in the video, e.g. 5): press Enter, then it records that long.
    """
    flush_keys()
    input("\n[Press Enter and start talking]")
    if seconds:
        print(f"Recording for {seconds:g} seconds...", flush=True)
        audio = sd.rec(int(seconds * RATE), samplerate=RATE, channels=1, dtype="float32")
        sd.wait()
    else:
        chunks: list[np.ndarray] = []
        with sd.InputStream(samplerate=RATE, channels=1, dtype="float32",
                            callback=lambda data, *_: chunks.append(data.copy())):
            input("Recording... press Enter when you're done")
        audio = np.concatenate(chunks) if chunks else np.zeros((0, 1), dtype="float32")
    print("Got it, thinking...", flush=True)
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
