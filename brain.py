"""Brain: a local language model served by Ollama. The message list is the memory."""

import os

import ollama

MODEL = os.environ.get("LLM_MODEL", "qwen3.5:4b")
# Where Ollama runs. Default is this computer; point it at another machine,
# e.g. OLLAMA_HOST=http://192.168.1.50:11434 for the GX10.
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")

SYSTEM_PROMPT = (
    "You are JARVIS, a witty British AI assistant. You are speaking out loud, "
    "so answer in one or two short sentences, with no lists, no markdown and no emojis."
)

client = ollama.Client(host=OLLAMA_HOST)
history = [{"role": "system", "content": SYSTEM_PROMPT}]


def think(text: str) -> str:
    """Add what the user said, send the whole history, remember the answer."""
    history.append({"role": "user", "content": text})
    response = client.chat(model=MODEL, messages=history, think=False)
    answer = response.message.content.strip()
    history.append({"role": "assistant", "content": answer})
    return answer


if __name__ == "__main__":
    # Test the memory: uv run brain.py
    print(think("Hello, my name is Stan."))
    print(think("What is my name?"))
