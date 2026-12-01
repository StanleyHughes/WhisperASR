"""Wake word: JARVIS only answers when you say its wake word first.

The wake word comes from, in order:
  1. the WAKE_WORD setting, e.g.  WAKE_WORD=friday uv run main.py
  2. the last one you set by voice ("change your wake word to Friday"), saved in settings.json
No wake word means push-to-talk with Enter.
"""

import difflib
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(HERE, "settings.json")
# How closely a heard word must match the wake word (0 to 1). Lower catches more
# mis-hearings ("Jarvi", "Travis") but also more false alarms.
SENSITIVITY = float(os.environ.get("WAKE_SENSITIVITY", "0.75"))

OFF_WORDS = {"", "none", "off", "no", "nothing"}


def _words(text: str) -> list[str]:
    return re.sub(r"[^a-z0-9' ]", " ", text.lower()).split()


def _load_settings() -> dict:
    try:
        with open(SETTINGS_FILE) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _initial() -> str | None:
    env = os.environ.get("WAKE_WORD")
    if env is not None:
        word = env.strip().lower()
    else:
        word = (_load_settings().get("wake_word") or "").strip().lower()
    return None if word in OFF_WORDS else word


current: str | None = _initial()


def set_wake_word(word: str | None) -> None:
    """Change the wake word right now, and remember it for next time."""
    global current
    word = (word or "").strip().lower()
    current = None if word in OFF_WORDS else word
    settings = _load_settings()
    settings["wake_word"] = current
    with open(SETTINGS_FILE, "w") as f:
        json.dump(settings, f, indent=2)


def find(text: str) -> str | None:
    """If `text` contains the wake word, return what was said after it ('' if nothing).
    Return None if the wake word wasn't said."""
    if not current:
        return text
    target = current.split()
    words = _words(text)
    n = len(target)
    for i in range(len(words) - n + 1):
        window = " ".join(words[i:i + n])
        if difflib.SequenceMatcher(None, window, " ".join(target)).ratio() >= SENSITIVITY:
            # Return the rest of the original sentence after the wake word.
            rest = words[i + n:]
            return " ".join(rest)
    return None


_CHANGE = re.compile(
    r"\b(?:change|set|switch|make)\s+(?:the\s+|your\s+|my\s+)?wake\s*word\s+(?:to|as|into)\s+(.+)",
    re.IGNORECASE,
)
_OFF = re.compile(r"\b(?:turn\s+off|disable|stop\s+using|remove)\s+(?:the\s+|your\s+)?wake\s*word", re.IGNORECASE)


def command(text: str) -> str | None:
    """Handle spoken wake word commands. Returns a reply to say, or None if it wasn't one."""
    if _OFF.search(text):
        set_wake_word(None)
        return "Wake word off. Press Enter when you want to talk to me, sir."
    m = _CHANGE.search(text)
    if m:
        new = " ".join(_words(m.group(1))[:3])  # up to three words, e.g. "hey friday"
        if not new:
            return None
        set_wake_word(new)
        return f"Done. From now on, say {new.title()} when you need me."
    return None


if __name__ == "__main__":
    print("Current wake word:", current)
    for t in ["Jarvis, what time is it?", "Travis what's the weather", "Hello there", "Jarvis."]:
        print(repr(t), "->", repr(find(t)))
