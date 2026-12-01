"""Ears: record the microphone and turn speech into text with whisper.cpp."""

import os
import re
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


def listen_for_speech(max_seconds: float = 15.0) -> str:
    """Hands-free: wait until someone speaks, record until they pause, save to input.wav.

    Uses the loudness of the mic compared with the room's background noise, measured
    when listening starts. Tune with SILENCE_SECONDS and MIC_SENSITIVITY.
    """
    block = int(RATE * 0.03)  # 30 ms
    pause_blocks = int(float(os.environ.get("SILENCE_SECONDS", "0.8")) / 0.03)
    preroll_blocks = 10  # keep 0.3 s before speech started, so the first word isn't lost
    factor = float(os.environ.get("MIC_SENSITIVITY", "3.0"))  # lower = picks up quieter speech

    with sd.InputStream(samplerate=RATE, channels=1, dtype="float32", blocksize=block) as stream:
        # Measure background noise for half a second.
        noise = [float(np.sqrt(np.mean(stream.read(block)[0] ** 2))) for _ in range(16)]
        threshold = max(0.008, float(np.median(noise)) * factor)

        before: list[np.ndarray] = []
        speech: list[np.ndarray] = []
        quiet = 0
        while True:
            data = stream.read(block)[0].copy()
            loud = float(np.sqrt(np.mean(data ** 2))) > threshold
            if not speech:
                before = (before + [data])[-preroll_blocks:]
                if loud:
                    speech = before[:]
                continue
            speech.append(data)
            quiet = 0 if loud else quiet + 1
            if quiet >= pause_blocks or len(speech) * 0.03 >= max_seconds:
                break
    sf.write(INPUT_WAV, np.concatenate(speech), RATE)
    return INPUT_WAV


def transcribe(path: str, prompt: str | None = None) -> str:
    """Run whisper-cli on an audio file and return only the words.

    `prompt` hints at words to expect (such as the wake word), so names are spelled right.
    """
    cmd = [WHISPER_BIN, "-m", WHISPER_MODEL, "-f", path, "-nt", "-np", "-t", THREADS]
    if prompt:
        cmd += ["--prompt", prompt]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True)
    # Whisper marks silence and noises like [BLANK_AUDIO] or (wind blowing): drop those.
    text = re.sub(r"\[[^\]]*\]|\([^)]*\)", " ", out.stdout)
    return " ".join(text.split())


if __name__ == "__main__":
    # Test: uv run ears.py some.wav   (or no argument to record 5 seconds)
    print(transcribe(sys.argv[1] if len(sys.argv) > 1 else record(5)))
