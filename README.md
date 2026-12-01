# JARVIS: fully local voice agent

Follows "Build a JARVIS Voice AI Agent for Free with Python (100% Local)" (https://youtu.be/W5fCtuBOono).
Nothing leaves your Mac: no API keys, no cloud.

| Part  | Tool                                  |
|-------|---------------------------------------|
| Ears  | whisper.cpp (`whisper-cli`, base.en)  |
| Brain | Ollama + `qwen3.5:2b`, thinking off (on this Mac or another machine) |
| Mouth | Kokoro via kokoro-onnx, voice `bm_george` |
| Mic/speaker | sounddevice                     |

## Files (same layout as the video)
| File | Job |
|------|-----|
| `ears.py` | Records the mic and transcribes with `whisper-cli` |
| `mouth.py` | Speaks with Kokoro and saves the audio |
| `brain.py` | Talks to Ollama; the message list is the memory |
| `wake.py` | Wake word: matching it, and changing it while JARVIS runs |
| `names.py` | Names skill: remembers people's and pets' names for good |
| `skills.py` | Skills answered by code (time, date, names, wake word, show skills) |
| `main.py` | The loop: listen, hear, think, speak, with a stopwatch per step |
| `demo_voice.py` | Makes five demo questions with a second voice (`af_heart`) |

## Run
```bash
./setup.sh                 # once: installs tools, downloads models
uv run main.py             # press Enter, talk, press Enter. Say "goodbye" to stop.
```
macOS asks for microphone permission for Terminal the first time.

Other ways to run it:
```bash
RECORD_SECONDS=5 uv run main.py      # fixed 5-second recording, as in the video
uv run demo_voice.py                 # make demo questions, then...
uv run main.py demo/*.wav            # ...run JARVIS on them without a mic
```
Each reply is also saved as `replies/reply_01.wav`, `reply_02.wav` and so on.

## Testing
Test one piece at a time, so if something breaks you know which one. Run everything
from this folder in Terminal.

**1. Setup.** If Ollama runs on the GX10, first `export OLLAMA_HOST=http://<GX10-IP>:11434`.
Then `./setup.sh`. It should end with "Done" (and, for the GX10, "Found qwen3.5:2b there").

**2. Mouth (speakers).** `uv run mouth.py`. You should hear a British voice say
"Good evening. I am JARVIS..."

**3. Ears (microphone).** `uv run ears.py`. Press Enter and talk for 5 seconds; it
prints what you said. The first time, macOS asks to let Terminal use the microphone:
click Allow and run it again.

**4. Brain (model and memory).** `uv run brain.py`. It greets Stan, then answers that
your name is Stan. Run it a second time: it should say "4 messages remembered", which
shows memory is saved.

**5. Skills.** `uv run skills.py`. It prints the list of skills, then the correct time and date, the skills summary, and "None" for the joke.

**6. Without a mic.** `uv run demo_voice.py`, then `uv run main.py demo/*.wav`. JARVIS
answers five spoken questions with timings. Check that it remembers the first question,
gives the right time, and stops at "Goodbye".

**7. Real conversation.** `uv run main.py`. Press Enter, ask "What's the capital of
Australia?", press Enter. After it answers, ask "What did I just ask you?" Then say
"Goodbye, Jarvis" to stop.

**8. Wake word.** `WAKE_WORD=jarvis uv run main.py`. Say "Jarvis, what time is it?"
(it answers), then "What time is it?" without the name (it's ignored). Then say "Jarvis,
change your wake word to Friday" and check that "Friday, what's the date?" works.

**9. Names.** `uv run main.py`. Say "Remember that my wife's name is Sarah", then
"What's my wife's name?" (it says Sarah). Stop with "goodbye", start it again, and ask
once more: it should still know.

**10. Clean up.** `rm memory.json settings.json names.json` resets JARVIS's memory, wake word and names.

## Using Ollama on another machine (e.g. the GX10)
If Ollama already runs on another computer on your network, the Mac only does the
hearing and speaking, and the thinking happens there.

1. On the GX10, let Ollama accept connections from your network (by default it only
   listens to itself):
   ```bash
   sudo systemctl edit ollama
   # add these two lines, save, then:
   #   [Service]
   #   Environment="OLLAMA_HOST=0.0.0.0:11434"
   sudo systemctl restart ollama
   ollama pull qwen3.5:2b
   ```
2. On the Mac, point JARVIS at it (use the GX10's address from `hostname -I`):
   ```bash
   export OLLAMA_HOST=http://192.168.1.50:11434
   ./setup.sh           # skips installing Ollama, checks the GX10 has the model
   uv run main.py
   ```
   Put the `export` line in `~/.zshrc` to make it stick.

Anyone on your network can then use that Ollama, so keep it on a trusted home network.
The GX10 can also run much bigger models than the Mac: pull one there and set `LLM_MODEL` to its name.

## Memory between runs
JARVIS saves the conversation to `memory.json` after every answer and loads it when it
starts, so it remembers you next time. It keeps the last 40 messages (change with
`MAX_MESSAGES=80`), because the model rereads all of them every turn.

To make it forget everything: `rm memory.json`

## Wake word (hands-free)
Give JARVIS a wake word and you don't need the keyboard: it listens all the time and
only answers when you say the word first. Everything still runs on your Mac.
```bash
WAKE_WORD=jarvis uv run main.py
```
Then just talk:
- **"Jarvis, what time is it?"** asks in one go.
- **"Jarvis?"** on its own: it says "Yes, sir?" and listens for your question.
- Anything said without the wake word is ignored (shown as `ignored:` in Terminal).

**Change it while it's running**, by voice:
- "Jarvis, change your wake word to Friday": from then on, say "Friday".
- "Friday, set your wake word to Hey Computer": up to three words work.
- "Friday, turn off the wake word": back to push-to-talk with Enter.

A wake word you set by voice is saved in `settings.json` and used next time too.
A `WAKE_WORD` setting overrides it at startup; `WAKE_WORD=off` starts in push-to-talk.
To use one by default, add `export WAKE_WORD=friday` to `~/.zshrc`.

The wake word only changes what JARVIS listens for; its name and personality stay
JARVIS (set in `brain.py`).

**Tuning**
| Setting | Default | What it does |
|---------|---------|--------------|
| `WAKE_SENSITIVITY` | `0.75` | How close a heard word must be to the wake word (0 to 1). Lower if it misses you, raise if it wakes by mistake. |
| `MIC_SENSITIVITY` | `3.0` | How much louder than the room you must be to count as speech. Lower for a quiet voice, raise in a noisy room. |
| `SILENCE_SECONDS` | `0.8` | How long a pause ends your sentence. Raise if it cuts you off mid-sentence. |

Short, distinctive names work best ("Jarvis", "Friday", "Computer"). Common words like
"hey" or "okay" on their own will wake it by mistake. Don't let JARVIS hear itself
through loud speakers: use headphones or keep the volume moderate.

## Choosing the model
JARVIS uses `qwen3.5:2b` by default: fast, and light enough for any machine.
Pull it on whichever machine runs Ollama (the GX10 if you use `OLLAMA_HOST`):
```bash
ollama pull qwen3.5:2b
```
The name is `qwen3.5`, not `qwen3.6`; Ollama has no `qwen3.6:2b`.

**Trade-off:** in the video the 2B model sometimes got facts wrong (it said the capital
of Australia is Sydney), while the 4B model was right every time but about half as fast.
To use the 4B model:
```bash
ollama pull qwen3.5:4b                   # on the Ollama machine, once
LLM_MODEL=qwen3.5:4b uv run main.py      # on the Mac, for one run
```
**Make it permanent** by adding it to your shell settings, then opening a new Terminal:
```bash
echo 'export LLM_MODEL=qwen3.5:4b' >> ~/.zshrc
```
Delete that line from `~/.zshrc` to go back to the 2B default. Any other model you've
pulled in Ollama works the same way. When JARVIS starts, it prints which model it's using.

## Changing the voice
JARVIS speaks with Kokoro's `bm_george` voice by default. Pick another with `VOICE`:
```bash
VOICE=af_heart uv run main.py
```
The first two letters of a voice name tell you its accent and gender:

| Prefix | Voice |
|--------|-------|
| `af_` | American female |
| `am_` | American male |
| `bf_` | British female |
| `bm_` | British male |

Some to try: `af_heart` (the best rated), `af_bella`, `af_nicole`, `af_sarah`,
`am_adam`, `am_michael`, `bf_emma`, `bf_isabella`, `bm_george`, `bm_lewis`.
JARVIS switches between British and American pronunciation to match the voice.

**Preview a voice** before using it: it says one test sentence.
```bash
VOICE=af_bella uv run mouth.py
```

**If the start or end of a reply gets cut off**, your speakers need longer to wake up
or finish. Add more silence around each reply (in seconds), for example:
```bash
AUDIO_LEAD_IN=1.0 AUDIO_TAIL=1.0 uv run main.py
```

**Make it permanent** by adding it to your shell settings, then opening a new Terminal:
```bash
echo 'export VOICE=af_bella' >> ~/.zshrc
```
To go back to the default, delete that line from `~/.zshrc`.

## Remembering names
JARVIS can remember names for good. They're saved in `names.json`, separate from the
conversation memory, so they stay even after old messages are dropped.

| Say | JARVIS |
|-----|--------|
| "Remember that my wife's name is Sarah." | Saves it |
| "Remember the dog is called Max." | Saves it |
| "Remember that Tom is my brother." | Saves it |
| "Remember my name is Stan." or "Call me Stan." | Saves your own name |
| "What's my wife's name?" / "What is the dog called?" | Answers from what it saved |
| "Who is Tom?" / "Who's my brother?" / "What's my name?" | Answers from what it saved |
| "What names do you know?" | Lists them all |
| "Forget my wife's name." / "Forget Tom." | Deletes that one |

With a wake word, put it first as usual ("Jarvis, remember that..."). Saying the same
person again updates their name. The model is also told the names, so a request like
"suggest a birthday message for my wife" can use "Sarah".

Whisper may spell an unusual name differently from how you do. To fix one, edit
`names.json` in any text editor. To forget everyone: `rm names.json`.

## Show skills
Say **"Show skills"** (or "What skills do you have?" / "What can you do?") and JARVIS
prints every skill with the phrases that use it, then says a short summary. You can also
print the list without starting JARVIS: `uv run skills.py`.

The list is built from the skills themselves, so a skill you add shows up automatically.

## Adding a skill
Skills live in `skills.py`. Each one is a function that gets what you said and returns
a sentence to say, or `None` to let the next skill (and finally the model) answer.

1. Write the function, for example:
   ```python
   def coin_skill(text: str) -> str | None:
       if "flip a coin" in text.lower():
           return random.choice(["Heads, sir.", "Tails, sir."])
       return None
   ```
2. Add it to the `SKILLS` list with a name, what it does, and example phrases:
   ```python
   Skill("Coin flip", "Flips a coin", ["Flip a coin"], coin_skill),
   ```
   Skills are tried from the top of the list down, and the first one that answers wins.

"Show skills" will now include it. The video suggests weather, timers and opening your
own apps next.

## Tweaks
- Bigger, more accurate brain: see [Choosing the model](#choosing-the-model)
- Better transcription: download `ggml-small.en.bin` and set `WHISPER_MODEL=models/ggml-small.en.bin`
- Different voice: see [Changing the voice](#changing-the-voice)

## Differences from the video
- Push-to-talk by default (Enter to start and stop) instead of a fixed 5 seconds; `RECORD_SECONDS=5` gives the video's behaviour.
- `OLLAMA_HOST` lets the brain run on another machine.
- whisper.cpp from Homebrew instead of building it with cmake; it uses Apple's Metal GPU automatically.
- Uses `qwen3.5:2b` by default for speed. The video picked the 4B model because the 2B one sometimes got facts wrong; switch with `LLM_MODEL=qwen3.5:4b`.
