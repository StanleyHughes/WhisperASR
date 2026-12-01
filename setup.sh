#!/usr/bin/env bash
# One-time setup on macOS (Apple Silicon). Run from this folder: ./setup.sh
set -euo pipefail
cd "$(dirname "$0")"

command -v brew >/dev/null || { echo "Install Homebrew first: https://brew.sh"; exit 1; }
brew install whisper-cpp uv portaudio

mkdir -p models
[ -f models/ggml-base.en.bin ] || curl -L -o models/ggml-base.en.bin \
  https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.en.bin
[ -f models/kokoro-v1.0.onnx ] || curl -L -o models/kokoro-v1.0.onnx \
  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
[ -f models/voices-v1.0.bin ] || curl -L -o models/voices-v1.0.bin \
  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin

uv python install 3.12
uv sync

MODEL="${LLM_MODEL:-qwen3.5:4b}"
if [ -n "${OLLAMA_HOST:-}" ] && [[ "$OLLAMA_HOST" != *localhost* && "$OLLAMA_HOST" != *127.0.0.1* ]]; then
  # Ollama runs on another machine: just check it's reachable and has the model.
  echo "Using remote Ollama at $OLLAMA_HOST"
  curl -fsS "$OLLAMA_HOST/api/tags" | grep -q "\"$MODEL\"" \
    && echo "Found $MODEL there." \
    || echo "WARNING: couldn't reach $OLLAMA_HOST or it doesn't have $MODEL. On that machine run: ollama pull $MODEL"
else
  brew install ollama
  pgrep -x ollama >/dev/null || (ollama serve >/dev/null 2>&1 &) ; sleep 2
  ollama pull "$MODEL"
fi

echo "Done. Start JARVIS with: uv run jarvis.py   (keep the same OLLAMA_HOST set)"
