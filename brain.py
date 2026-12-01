"""Brain: a local language model served by Ollama. The message list is the memory.

The conversation is saved to memory.json after every answer and loaded at startup,
so JARVIS remembers you between runs. Delete memory.json to make it forget.
"""

import json
import os

import ollama

import names

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.environ.get("LLM_MODEL", "qwen3.5:2b")
# Where Ollama runs. Default is this computer; point it at another machine,
# e.g. OLLAMA_HOST=http://192.168.1.50:11434 for the GX10.
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
MEMORY_FILE = os.environ.get("MEMORY_FILE", os.path.join(HERE, "memory.json"))
# The model rereads the whole list every turn, so only keep the most recent messages.
MAX_MESSAGES = int(os.environ.get("MAX_MESSAGES", "40"))

SYSTEM_PROMPT = (
    "You are JARVIS, a witty British AI assistant. You are speaking out loud, "
    "so answer in one or two short sentences, with no lists, no markdown and no emojis."
)

client = ollama.Client(host=OLLAMA_HOST)


def load_memory() -> list[dict]:
    try:
        with open(MEMORY_FILE) as f:
            saved = [m for m in json.load(f) if m.get("role") in ("user", "assistant")]
    except (FileNotFoundError, json.JSONDecodeError):
        saved = []
    return saved


def save_memory() -> None:
    tmp = MEMORY_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(history[1:], f, indent=2)
    os.replace(tmp, MEMORY_FILE)


# The system prompt always comes first and is never saved, so editing it takes effect.
history = [{"role": "system", "content": SYSTEM_PROMPT}] + load_memory()


def think(text: str) -> str:
    """Add what the user said, send the whole history, remember the answer."""
    global history
    history.append({"role": "user", "content": text})
    # Tell the model the names it knows, so "say hello to my wife" uses her name.
    known = names.summary()
    messages = history[:1] + ([{"role": "system", "content": known}] if known else []) + history[1:]
    response = client.chat(model=MODEL, messages=messages, think=False)
    answer = response.message.content.strip()
    history.append({"role": "assistant", "content": answer})
    history = history[:1] + history[1:][-MAX_MESSAGES:]
    save_memory()
    return answer


if __name__ == "__main__":
    # Test the memory: uv run brain.py   (run it twice: the second run still knows your name)
    print(f"{len(history) - 1} messages remembered from earlier runs.")
    print(think("Hello, my name is Stan."))
    print(think("What is my name?"))
