# JARVIS: fully local voice agent

Follows "Build a JARVIS Voice AI Agent for Free with Python (100% Local)" (https://youtu.be/W5fCtuBOono).
Nothing leaves your Mac: no API keys, no cloud.

| Part  | Tool                                  |
|-------|---------------------------------------|
| Ears  | whisper.cpp (`whisper-cli`, base.en)  |
| Brain | Ollama + `qwen3.5:4b`, thinking off   |
| Mouth | Kokoro via kokoro-onnx, voice `bm_george` |
| Mic/speaker | sounddevice                     |

## Run
```bash
./setup.sh          # once: installs tools, downloads ~4 GB of models
uv run jarvis.py    # press Enter to talk, Enter to stop
```
macOS will ask for microphone permission for your terminal the first time.

## Tweaks
- Smaller/faster brain: `LLM_MODEL=qwen3.5:2b uv run jarvis.py`
- Better transcription: download `ggml-small.en.bin` and set `WHISPER_MODEL=models/ggml-small.en.bin`
- Different voice: `VOICE=af_heart uv run jarvis.py`

## Differences from the video
- Push-to-talk with Enter (the video's server had no mic; on a Mac you talk directly).
- whisper.cpp from Homebrew instead of building it with cmake; it uses Apple's Metal GPU automatically.
