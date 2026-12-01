# JARVIS: fully local voice agent

Follows "Build a JARVIS Voice AI Agent for Free with Python (100% Local)" (https://youtu.be/W5fCtuBOono).
Nothing leaves your Mac: no API keys, no cloud.

| Part  | Tool                                  |
|-------|---------------------------------------|
| Ears  | whisper.cpp (`whisper-cli`, base.en)  |
| Brain | Ollama + `qwen3.5:4b`, thinking off (on this Mac or another machine) |
| Mouth | Kokoro via kokoro-onnx, voice `bm_george` |
| Mic/speaker | sounddevice                     |

## Run
```bash
./setup.sh          # once: installs tools, downloads ~4 GB of models
uv run jarvis.py    # press Enter to talk, Enter to stop
```
macOS will ask for microphone permission for your terminal the first time.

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
   ollama pull qwen3.5:4b
   ```
2. On the Mac, point JARVIS at it (use the GX10's address from `hostname -I`):
   ```bash
   export OLLAMA_HOST=http://192.168.1.50:11434
   ./setup.sh           # skips installing Ollama, checks the GX10 has the model
   uv run jarvis.py
   ```
   Put the `export` line in `~/.zshrc` to make it stick.

Anyone on your network can then use that Ollama, so keep it on a trusted home network.
The GX10 can also run much bigger models than the Mac: pull one there and set `LLM_MODEL` to its name
(pull it on the GX10 first).

## Tweaks
- Smaller/faster brain: `LLM_MODEL=qwen3.5:2b uv run jarvis.py`
- Better transcription: download `ggml-small.en.bin` and set `WHISPER_MODEL=models/ggml-small.en.bin`
- Different voice: `VOICE=af_heart uv run jarvis.py`

## Differences from the video
- Push-to-talk with Enter (the video's server had no mic; on a Mac you talk directly).
- whisper.cpp from Homebrew instead of building it with cmake; it uses Apple's Metal GPU automatically.
