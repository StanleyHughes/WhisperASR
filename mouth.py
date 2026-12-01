"""Mouth: turn text into speech with Kokoro (kokoro-onnx)."""

import os
import re

import numpy as np
import sounddevice as sd
import soundfile as sf
from kokoro_onnx import Kokoro

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, "models")
VOICE = os.environ.get("VOICE", "bm_george")  # b = British, m = male

# Silence added around each reply. Many speakers (Bluetooth, HDMI monitors, some USB
# devices) take a moment to wake up and swallow the first words, and playback can stop
# before the last sound has left the speaker. Raise these if words still get cut.
LEAD_IN = float(os.environ.get("AUDIO_LEAD_IN", "0.4"))
TAIL = float(os.environ.get("AUDIO_TAIL", "0.6"))

# Load the model once.
kokoro = Kokoro(os.path.join(MODELS, "kokoro-v1.0.onnx"), os.path.join(MODELS, "voices-v1.0.bin"))


def _sentences(text: str) -> list[str]:
    """Speak sentence by sentence, so long replies never hit Kokoro's length limit."""
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p for p in parts if p]


def speak(text: str, path: str = "reply.wav", voice: str = VOICE, play: bool = True) -> str:
    """Say `text` out loud, and save it as a WAV file."""
    lang = "en-gb" if voice.startswith("b") else "en-us"
    chunks, rate = [], 24000
    for sentence in _sentences(text) or [text]:
        samples, rate = kokoro.create(sentence, voice=voice, speed=1.0, lang=lang)
        chunks.append(samples)
        chunks.append(np.zeros(int(0.15 * rate), dtype=samples.dtype))  # short pause
    audio = np.concatenate(chunks).astype("float32")
    sf.write(path, audio, rate)
    if play:
        padded = np.concatenate([np.zeros(int(LEAD_IN * rate), "float32"), audio,
                                 np.zeros(int(TAIL * rate), "float32")])
        sd.play(padded, rate, blocking=True)
    return path


if __name__ == "__main__":
    # Test: uv run mouth.py
    speak("Good evening. I am JARVIS, and I am at your service. "
          "If you can hear this whole sentence, including the last word, the speakers work perfectly.")
