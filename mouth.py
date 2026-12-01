"""Mouth: turn text into speech with Kokoro (kokoro-onnx)."""

import os

import sounddevice as sd
import soundfile as sf
from kokoro_onnx import Kokoro

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, "models")
VOICE = os.environ.get("VOICE", "bm_george")  # b = British, m = male

# Load the model once.
kokoro = Kokoro(os.path.join(MODELS, "kokoro-v1.0.onnx"), os.path.join(MODELS, "voices-v1.0.bin"))


def speak(text: str, path: str = "reply.wav", voice: str = VOICE, play: bool = True) -> str:
    """Say `text` out loud, and save it as a WAV file."""
    lang = "en-gb" if voice.startswith("b") else "en-us"
    samples, rate = kokoro.create(text, voice=voice, speed=1.0, lang=lang)
    sf.write(path, samples, rate)
    if play:
        sd.play(samples, rate)
        sd.wait()
    return path


if __name__ == "__main__":
    # Test: uv run mouth.py
    speak("Good evening. I am JARVIS, and I am at your service.")
