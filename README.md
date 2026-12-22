# Veyra

A local AI chat app. It runs entirely on your computer and needs no internet after setup.

## Setup

1. Install Ollama from https://ollama.com (on Arch/CachyOS: `sudo pacman -S ollama`).
2. Start it: `sudo systemctl enable --now ollama`
3. Download a model: `ollama pull qwen3.5:2b`
4. Start Veyra. On Linux, run `chmod +x install.sh && ./install.sh`, then open Veyra from your app menu.

Use **⚙ Settings** to change the model or Veyra's personality.