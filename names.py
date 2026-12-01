"""Names skill: remember people's (and pets') names, for good.

  "Remember that my wife's name is Sarah."     "What's my wife's name?"
  "Remember the dog is called Max."            "What is the dog called?"
  "Remember that Tom is my brother."           "Who is Tom?"
  "Remember my name is Stan."  / "Call me Stan."   "What's my name?"
  "What names do you know?"                    "Forget my wife's name."  / "Forget Tom."

Names are saved in names.json, separate from the conversation memory, so they're kept
even after old messages drop out of memory.json.
"""

import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES_FILE = os.environ.get("NAMES_FILE", os.path.join(HERE, "names.json"))
ME = "me"


def load() -> dict[str, str]:
    try:
        with open(NAMES_FILE) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save(names: dict[str, str]) -> None:
    with open(NAMES_FILE, "w") as f:
        json.dump(names, f, indent=2, sort_keys=True)


def _clean(text: str) -> str:
    return re.sub(r"[^\w' -]", " ", text).strip()


def _who(text: str) -> str:
    """'my wife' / 'the dog' / 'our neighbour's' -> 'wife' / 'dog' / 'neighbour'."""
    w = _clean(text).lower()
    w = re.sub(r"^(?:that\s+)?(?:my|the|our|his|her|a)\s+", "", w)
    w = re.sub(r"'s$|s'$", "", w).strip()
    return ME if w in ("i", "me", "my", "myself", "") else w


def _name(text: str) -> str:
    words = _clean(text).split()[:4]
    return " ".join(x.capitalize() for x in words)


def _phrase(who: str) -> str:
    return "your" if who == ME else f"your {who}'s"


def _role(who: str) -> str:
    return "you" if who == ME else f"your {who}"


# Patterns are tried in order. Whisper adds punctuation, so text is matched loosely.
REMEMBER = [
    # "remember my name is Stan", "call me Stan"
    (re.compile(r"\bremember\s+(?:that\s+)?my\s+name\s+is\s+(?P<name>.+)", re.I), ME),
    (re.compile(r"^\W*(?:\w+\W+)?call\s+me\s+(?P<name>(?!a\b|an\b|the\b|later\b|back\b|when\b|if\b)[\w'-]+(?:\s+[\w'-]+)?)\W*$", re.I), ME),
    # "remember (that) my wife's name is Sarah"
    (re.compile(r"\bremember\s+(?:that\s+)?(?P<who>.+?)(?:'s|s')?\s+name\s+is\s+(?P<name>.+)", re.I), None),
    # "remember (that) the dog is called / named Max"
    (re.compile(r"\bremember\s+(?:that\s+)?(?P<who>.+?)\s+is\s+(?:called|named)\s+(?P<name>.+)", re.I), None),
    # "remember (that) Tom is my brother"
    (re.compile(r"\bremember\s+(?:that\s+)?(?P<name>.+?)\s+is\s+(?P<who>(?:my|our|the)\s+.+)", re.I), None),
]
FORGET = re.compile(r"\bforget\s+(?:about\s+)?(?P<what>.+)", re.I)
LIST = re.compile(r"\b(?:what|which)\s+names\s+do\s+you\s+(?:know|remember)|\bwho\s+do\s+you\s+(?:know|remember)", re.I)
RECALL = [
    re.compile(r"\bwhat(?:'s|\s+is)\s+my\s+name\b", re.I),
    re.compile(r"\bwhat(?:'s|\s+is|\s+was)\s+(?P<who>(?:my|our|the)\s+.+?)(?:'s|s')\s+name\b", re.I),
    re.compile(r"\bwhat(?:'s|\s+is)\s+(?P<who>(?:my|our|the)\s+.+?)\s+(?:called|named)\b", re.I),
    re.compile(r"\bwho(?:'s|\s+is)\s+(?P<who>(?:my|our)\s+[\w' -]+)", re.I),
]
WHO_IS = re.compile(r"\bwho(?:'s|\s+is)\s+(?P<name>[\w' -]+)", re.I)


def handle(text: str) -> str | None:
    """Answer a names question or command, or return None if it isn't one."""
    names = load()

    m = FORGET.search(text)
    if m and ("name" in text.lower() or m.group("what")):
        target = _clean(re.sub(r"(?:'s|s')?\s+name$", "", m.group("what").strip(" .?!")))
        who = _who(target)
        if who in names:
            del names[who]
            save(names)
            return f"Forgotten, sir. I no longer know {_phrase(who)} name."
        for k, v in list(names.items()):
            if v.lower() == target.lower():
                del names[k]
                save(names)
                return f"Forgotten, sir. I no longer know who {v} is."
        if "name" in text.lower():
            return f"I didn't know {_phrase(who)} name in the first place, sir."
        return None  # "forget it" etc.: let the model handle it

    for pattern, fixed in REMEMBER:
        m = pattern.search(text)
        if m:
            who = fixed or _who(m.group("who"))
            name = _name(m.group("name"))
            if not name:
                return None
            names[who] = name
            save(names)
            if who == ME:
                return f"Very good. I'll call you {name} from now on."
            return f"Noted, sir. {_role(who).capitalize()} is {name}. I'll remember that."

    if LIST.search(text):
        if not names:
            return "I don't know anyone's name yet, sir. Tell me to remember one."
        parts = [f"{_role(k)} {'are' if k == ME else 'is'} {v}" for k, v in sorted(names.items())]
        return "I know that " + ", ".join(parts[:-1]) + (" and " if len(parts) > 1 else "") + parts[-1] + "."

    for pattern in RECALL:
        m = pattern.search(text)
        if m:
            who = _who(m.groupdict().get("who") or "my")
            if who in names:
                if who == ME:
                    return f"You're {names[who]}, sir."
                return f"{_phrase(who).capitalize()} name is {names[who]}, sir."
            return f"I'm afraid I don't know {_phrase(who)} name yet, sir. Tell me to remember it."

    m = WHO_IS.search(text)
    if m:
        asked = _clean(m.group("name")).lower()
        for k, v in names.items():
            if v.lower() == asked or v.lower().split()[0] == asked:
                return f"{v} is {_role(k)}, sir." if k != ME else f"{v} is you, sir."
    return None


def summary() -> str:
    """One line for the model, so it can use the names in normal conversation."""
    names = load()
    if not names:
        return ""
    return "Names you know: " + "; ".join(
        f"the user is {v}" if k == ME else f"the user's {k} is {v}" for k, v in sorted(names.items())
    ) + "."
