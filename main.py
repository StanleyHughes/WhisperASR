"""JARVIS: listen, hear, think, speak, in a loop.

Microphone:  uv run main.py            (press Enter, talk, press Enter)
Fixed 5 s:   RECORD_SECONDS=5 uv run main.py   (the video's way)
Demo files:  uv run main.py demo/*.wav
Say "goodbye" to stop.
"""

import os
import sys
import time

from brain import MODEL, OLLAMA_HOST, history, think
from ears import record, transcribe
from mouth import speak
from skills import skill

REPLIES = "replies"
RECORD_SECONDS = float(os.environ.get("RECORD_SECONDS", "0")) or None
demo_files = sys.argv[1:]


def listen() -> str | None:
    """Next bit of audio: a demo file, or the microphone."""
    if demo_files:
        return demo_files.pop(0)
    if len(sys.argv) > 1:
        return None  # demo files ran out
    input("\n[Press Enter to talk]")
    return record(RECORD_SECONDS)


def turn(audio: str, n: int) -> str:
    start = time.perf_counter()

    heard = transcribe(audio)
    t_hear = time.perf_counter()
    print(f"You ({t_hear - start:.1f}s): {heard}")

    # Skills answer first; only ask the model when no skill knows the answer.
    answer = skill(heard) or think(heard)
    t_think = time.perf_counter()
    print(f"JARVIS ({t_think - t_hear:.1f}s): {answer}")

    speak(answer, path=os.path.join(REPLIES, f"reply_{n:02d}.wav"))
    t_end = time.perf_counter()
    print(f"(speak {t_end - t_think:.1f}s, total {t_end - start:.1f}s)")
    return heard


def main() -> None:
    os.makedirs(REPLIES, exist_ok=True)
    print(f"JARVIS online. Brain: {MODEL} at {OLLAMA_HOST}. Say 'goodbye' to stop.")
    if len(history) > 1:
        print(f"Remembering {len(history) - 1} messages from earlier (delete memory.json to forget).")
    n = 1
    while (audio := listen()) is not None:
        heard = turn(audio, n)
        n += 1
        if "goodbye" in heard.lower():
            break


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
