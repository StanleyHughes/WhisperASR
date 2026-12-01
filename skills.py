"""Skills: things the model can't know, answered by code.

Rule from the video: if your code knows the answer, your code answers it.
Each skill is a function that returns a reply, or None to let the next skill
(and finally the model) answer.

To add a skill: write the function, then add it to SKILLS with a name, what it
does, and example phrases. "Show skills" lists everything in SKILLS, so new
skills show up there automatically.
"""

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Callable

import names
import wake


@dataclass
class Skill:
    name: str
    does: str
    say: list[str]
    handle: Callable[[str], str | None]


def time_skill(text: str) -> str | None:
    if "time" in text.lower():
        return f"It's {datetime.now().strftime('%-I:%M %p')}, sir."
    return None


def date_skill(text: str) -> str | None:
    words = text.lower()
    if "date" in words or "what day" in words:
        return f"Today is {datetime.now().strftime('%A, %B %-d, %Y')}, sir."
    return None


_SHOW = re.compile(
    r"\b(?:show|list|print|tell\s+me)\s+(?:me\s+)?(?:your\s+|the\s+|all\s+)?skills\b"
    r"|\bwhat\s+skills\b|\bwhat\s+can\s+you\s+do\b",
    re.I,
)


def show_skills_skill(text: str) -> str | None:
    if not _SHOW.search(text):
        return None
    print(skills_table())
    names_list = ", ".join(s.name.lower() for s in SKILLS[:-1]) + " and " + SKILLS[-1].name.lower()
    return f"I have {len(SKILLS)} skills: {names_list}. I've printed how to use each one, sir."


# Order matters: the first skill that answers wins.
SKILLS: list[Skill] = [
    Skill("Show skills", "Prints every skill and how to use it",
          ["Show skills", "What skills do you have?", "What can you do?"], show_skills_skill),
    Skill("Wake word", "Changes or turns off the wake word while running",
          ["Change your wake word to Friday", "Set your wake word to Hey Computer", "Turn off the wake word"],
          wake.command),
    Skill("Names", "Remembers, recalls and forgets names (saved in names.json)",
          ["Remember that my wife's name is Sarah", "Remember the dog is called Max", "Call me Stan",
           "What's my wife's name?", "Who is Tom?", "What names do you know?", "Forget my wife's name"],
          names.handle),
    Skill("Time", "Tells the current time", ["What time is it?"], time_skill),
    Skill("Date", "Tells today's date", ["What's the date?", "What day is it?"], date_skill),
]


def skills_table() -> str:
    lines = ["", "=== JARVIS skills ==="]
    for s in SKILLS:
        lines.append(f"\n{s.name}: {s.does}")
        lines += [f'  say: "{p}"' for p in s.say]
    lines.append("\nAnything else goes to the model. Say \"goodbye\" to stop.\n")
    return "\n".join(lines)


def skill(text: str) -> str | None:
    for s in SKILLS:
        answer = s.handle(text)
        if answer:
            return answer
    return None


if __name__ == "__main__":
    print(skills_table())
    for q in ["What time is it?", "What's the date today?", "What can you do?", "Tell me a joke."]:
        print(q, "->", skill(q))
