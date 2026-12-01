"""Make demo questions with a second Kokoro voice (af_heart), for testing without a mic.

Run:  uv run demo_voice.py      then:  uv run main.py demo/*.wav
"""

import os

from mouth import speak

QUESTIONS = [
    "What is the capital of Australia?",
    "Give me one tip for staying focused while working.",
    "What was the first thing I asked you?",
    "What time is it?",
    "Goodbye, Jarvis.",
]

if __name__ == "__main__":
    os.makedirs("demo", exist_ok=True)
    for i, q in enumerate(QUESTIONS, 1):
        path = speak(q, path=f"demo/q{i}.wav", voice="af_heart", play=False)
        print(path, "-", q)
