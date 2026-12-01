"""JARVIS: listen, hear, think, speak, in a loop.

Microphone:  uv run main.py            (press Enter, talk, press Enter when done)
Wake word:   WAKE_WORD=jarvis uv run main.py   (hands-free: "Jarvis, what time is it?")
Fixed 5 s:   RECORD_SECONDS=5 uv run main.py   (the video's way)
Demo files:  uv run main.py demo/*.wav
Say "goodbye" to stop. Say "change your wake word to Friday" to change it while running.
"""

import os
import sys
import time

import wake
from brain import MODEL, OLLAMA_HOST, history, think
from ears import listen_for_speech, record, transcribe
from mouth import speak
from skills import skill

REPLIES = "replies"
RECORD_SECONDS = float(os.environ.get("RECORD_SECONDS", "0")) or None
FOLLOW_UP_SECONDS = 8  # after "Jarvis?" on its own, how long to wait for the question
demo_files = sys.argv[1:]
counter = 0


def say(text: str) -> None:
    global counter
    counter += 1
    speak(text, path=os.path.join(REPLIES, f"reply_{counter:02d}.wav"))


def hear(audio: str) -> tuple[str, float]:
    start = time.perf_counter()
    text = transcribe(audio, prompt=wake.current.title() if wake.current else None)
    return text, time.perf_counter() - start


def listen() -> str | None:
    """Return the next thing said to JARVIS as text, or None when demo files run out."""
    if demo_files:
        text, secs = hear(demo_files.pop(0))
        print(f"You ({secs:.1f}s): {text}")
        return text
    if len(sys.argv) > 1:
        return None

    if not wake.current:  # push-to-talk
        text, secs = hear(record(RECORD_SECONDS))
        print(f"You ({secs:.1f}s): {text}")
        return text

    # Hands-free: ignore everything until the wake word is heard.
    print(f"\n(Listening for \"{wake.current.title()}\"...)", flush=True)
    while wake.current:
        text, secs = hear(listen_for_speech())
        if not text:
            continue
        rest = wake.find(text)
        if rest is None:
            print(f"  (ignored: {text})")
            continue
        print(f"You ({secs:.1f}s): {text}")
        if len(rest.split()) >= 2:  # "Jarvis, what time is it?": the question came with it
            return text
        # Just the wake word: answer, then take the next sentence as the question.
        speak("Yes, sir?", path=os.path.join(REPLIES, "yes.wav"))
        text, secs = hear(listen_for_speech(max_seconds=FOLLOW_UP_SECONDS))
        print(f"You ({secs:.1f}s): {text}")
        if text:
            return text
    return listen()  # wake word was turned off while listening


def turn(heard: str) -> None:
    start = time.perf_counter()
    # Wake word commands first, then skills, and only then the model.
    answer = wake.command(heard) or skill(heard) or think(heard)
    t_think = time.perf_counter()
    print(f"JARVIS ({t_think - start:.1f}s): {answer}")
    say(answer)
    print(f"(speak {time.perf_counter() - t_think:.1f}s)")


def main() -> None:
    os.makedirs(REPLIES, exist_ok=True)
    print(f"JARVIS online. Brain: {MODEL} at {OLLAMA_HOST}. Say 'goodbye' to stop.")
    if wake.current:
        print(f"Wake word: \"{wake.current.title()}\". Say \"change your wake word to ...\" to change it.")
    if len(history) > 1:
        print(f"Remembering {len(history) - 1} messages from earlier (delete memory.json to forget).")
    while (heard := listen()) is not None:
        if not heard:
            print("(didn't catch that)")
            continue
        turn(heard)
        if "goodbye" in heard.lower():
            break


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
