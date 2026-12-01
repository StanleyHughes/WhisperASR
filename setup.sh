#!/usr/bin/env bash
# One-time setup on macOS (Apple Silicon). Run from this folder: ./setup.sh
set -euo pipefail
cd "$(dirname "$0")"

command -v brew >/dev/null || { echo "Install Homebrew first: https://brew.sh"; exit 1; }
brew install whisper-cpp uv ollama portaudio

mkdir -p models
[ -f models/ggml-base.en.bin ] || curl -L -o models/ggml-base.en.bin \
  https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.en.bin
[ -f models/kokoro-v1.0.onnx ] || curl -L -o models/kokoro-v1.0.onnx \
  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
[ -f models/voices-v1.0.bin ] || curl -L -o models/voices-v1.0.bin \
  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin

uv python install 3.12
uv sync

pgrep -x ollama >/dev/null || (ollama serve >/dev/null 2>&1 &) ; sleep 2
ollama pull qwen3.5:4b

echo "Done. Start JARVIS with: uv run jarvis.py"
