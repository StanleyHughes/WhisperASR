"""Skills: things the model can't know, answered by code.

Rule from the video: if your code knows the answer, your code answers it.
Return a string to answer, or None to let the model answer.
"""

from datetime import datetime

import names


def skill(text: str) -> str | None:
    # Remembering and recalling names (see names.py).
    answer = names.handle(text)
    if answer:
        return answer
    words = text.lower()
    now = datetime.now()
    if "time" in words:
        return f"It's {now.strftime('%-I:%M %p')}, sir."
    if "date" in words or "what day" in words:
        return f"Today is {now.strftime('%A, %B %-d, %Y')}, sir."
    return None


if __name__ == "__main__":
    for q in ["What time is it?", "What's the date today?", "What names do you know?", "Tell me a joke."]:
        print(q, "->", skill(q))
