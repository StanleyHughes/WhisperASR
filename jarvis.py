"""JARVIS: a fully local voice AI agent.

Ears:  whisper.cpp (whisper-cli) for speech-to-text
Brain: a local model served by Ollama
Mouth: Kokoro (kokoro-onnx) for text-to-speech
"""

import os
import subprocess
import sys
import tempfile
import threading

import numpy as np
import ollama
import sounddevice as sd
import soundfile as sf
from kokoro_onnx import Kokoro

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, "models")

WHISPER_BIN = os.environ.get("WHISPER_BIN", "whisper-cli")
WHISPER_MODEL = os.environ.get("WHISPER_MODEL", os.path.join(MODELS, "ggml-base.en.bin"))
LLM_MODEL = os.environ.get("LLM_MODEL", "qwen3.5:4b")
# Where Ollama runs. Default is this Mac; point it at another machine, e.g. http://192.168.1.50:11434
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
KOKORO_MODEL = os.path.join(MODELS, "kokoro-v1.0.onnx")
KOKORO_VOICES = os.path.join(MODELS, "voices-v1.0.bin")
VOICE = os.environ.get("VOICE", "bm_george")

MIC_RATE = 16000  # whisper.cpp wants 16 kHz mono

SYSTEM_PROMPT = (
    "You are JARVIS, a witty, polite British AI assistant. "
    "Your replies are spoken aloud, so keep them short (one to three sentences), "
    "conversational, and free of markdown, lists, emoji or code."
)


# ---------- Ears ----------
def record() -> np.ndarray:
    """Record from the default mic until the user presses Enter."""
    chunks: list[np.ndarray] = []
    stop = threading.Event()

    def callback(indata, frames, time, status):
        chunks.append(indata.copy())

    input("\n[Press Enter to talk]")
    with sd.InputStream(samplerate=MIC_RATE, channels=1, dtype="float32", callback=callback):
        threading.Thread(target=lambda: (input("Listening... press Enter to stop"), stop.set()), daemon=True).start()
        stop.wait()
    return np.concatenate(chunks) if chunks else np.zeros(0, dtype="float32")


def transcribe(audio: np.ndarray) -> str:
    if audio.size < MIC_RATE // 2:  # under half a second
        return ""
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        path = f.name
    try:
        sf.write(path, audio, MIC_RATE)
        out = subprocess.run(
            [WHISPER_BIN, "-m", WHISPER_MODEL, "-f", path, "-nt", "-np"],
            capture_output=True, text=True, check=True,
        )
        return out.stdout.strip()
    finally:
        os.remove(path)


# ---------- Brain ----------
history = [{"role": "system", "content": SYSTEM_PROMPT}]
llm = ollama.Client(host=OLLAMA_HOST)


def think(text: str) -> str:
    history.append({"role": "user", "content": text})
    response = llm.chat(model=LLM_MODEL, messages=history, think=False)
    reply = response.message.content.strip()
    history.append({"role": "assistant", "content": reply})
    return reply


# ---------- Mouth ----------
kokoro = Kokoro(KOKORO_MODEL, KOKORO_VOICES)


def speak(text: str) -> None:
    samples, rate = kokoro.create(text, voice=VOICE, speed=1.0, lang="en-gb")
    sd.play(samples, rate)
    sd.wait()


# ---------- Loop ----------
def main() -> None:
    print(f"JARVIS online (brain: {LLM_MODEL} at {OLLAMA_HOST}). Say 'goodbye' to quit, Ctrl+C to force quit.")
    speak("At your service.")
    while True:
        heard = transcribe(record())
        if not heard:
            print("(didn't catch that)")
            continue
        print(f"You: {heard}")
        if "goodbye" in heard.lower():
            speak("Goodbye.")
            break
        reply = think(heard)
        print(f"JARVIS: {reply}")
        speak(reply)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
