
<pre align="center">
██╗███╗   ██╗███████╗██╗███╗   ██╗██╗████████╗██╗   ██╗
██║████╗  ██║██╔════╝██║████╗  ██║██║╚══██╔══╝╚██╗ ██╔╝
██║██╔██╗ ██║█████╗  ██║██╔██╗ ██║██║   ██║    ╚████╔╝ 
██║██║╚██╗██║██╔══╝  ██║██║╚██╗██║██║   ██║     ╚██╔╝  
██║██║ ╚████║██║     ██║██║ ╚████║██║   ██║      ██║   
╚═╝╚═╝  ╚═══╝╚═╝     ╚═╝╚═╝  ╚═══╝╚═╝   ╚═╝      ╚═╝   

 █████╗ ██████╗  ██████╗ █████╗ ██████╗ ███████╗
██╔══██╗██╔══██╗██╔════╝██╔══██╗██╔══██╗██╔════╝
███████║██████╔╝██║     ███████║██║  ██║█████╗  
██╔══██║██╔══██╗██║     ██╔══██║██║  ██║██╔══╝  
██║  ██║██║  ██║╚██████╗██║  ██║██████╔╝███████╗
╚═╝  ╚═╝╚═╝  ╚═╝ ╚═════╝╚═╝  ╚═╝╚═════╝ ╚══════╝
</pre>

<p align="center">
  <a href="https://discord.gg/5xXzkMu8Zk">
    <img src="https://img.shields.io/badge/Discord-7289DA?logo=discord&logoColor=white" alt="Discord" /></a>
  <a href="docs/README.md#installation" title="Check out our instructions">
    <img src="https://img.shields.io/badge/Windows-11-0078D6?logo=windows&logoColor=white" alt="Windows 11" /></a>
  <a href="https://lemonade-server.ai/#linux" title="Ubuntu 24.04 & 25.04 Supported">
    <img src="https://img.shields.io/badge/Ubuntu-24.04%20%7C%2025.04-E95420?logo=ubuntu&logoColor=white" alt="Ubuntu 24.04 | 25.04" /></a>
  <a href="#installation" title="Check out our instructions">
    <img src="https://img.shields.io/badge/Python-3.10--3.13-blue?logo=python&logoColor=white" alt="Made with Python" /></a>
  <a href="https://github.com/lemonade-sdk/infinity-arcade/releases/latest" title="Download the latest release">
    <img src="https://img.shields.io/github/v/release/lemonade-sdk/infinity-arcade?include_prereleases" alt="Latest Release" /></a>
  <a href="https://tooomm.github.io/github-release-stats/?username=lemonade-sdk&repository=infinity-arcade">
    <img src="https://img.shields.io/github/downloads/lemonade-sdk/infinity-arcade/total.svg" alt="GitHub downloads" /></a>
  <a href="https://github.com/lemonade-sdk/infinity-arcade/blob/main/LICENSE">
    <img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License: MIT" /></a>
  <a href="https://star-history.com/#lemonade-sdk/infinity-arcade">
    <img src="https://img.shields.io/badge/Star%20History-View-brightgreen" alt="Star History Chart" /></a>
</p>

Create playable retro-style games with LLMs in minutes! Enter your prompt and your game pops open, it's that simple.

Push your imagination to the limit, it's 100% free and local.

![Infinity Arcade GIF](https://github.com/lemonade-sdk/assets/blob/main/arcade/infinity-arcade-demo.gif?raw=true)


## Hardware Requirement

Infinity Arcade will detect the hardware you have available and load a recommended LLM.

| Configuration | GPU/APU | Memory | Disk Space | LLM |
|---------------|---------|---------|---------|---------|
| **Minimum (CPU)** | Ryzen AI 7000-series chip or newer | 32 GB RAM | 5 GB | [Playable1-GGUF](https://huggingface.co/playable/Playable1-GGUF) |
| **Suggested (iGPU)** | Ryzen AI 300-series chip or newer | 32 GB RAM | 5 GB | [Playable1-GGUF](https://huggingface.co/playable/Playable1-GGUF) |
| **Suggested (dGPU)** | Radeon 7800XT or newer | 16 GB VRAM | 20 GB | Qwen3-Coder-30B |
| **Suggested (APU)** | Strix Halo (Ryzen AI MAX 395) | 64 GB unified memory | 20 GB | Qwen3-Coder-30B |

## Quick Start


<p align="center">Windows: click this:</p>
<p align="center">
   <a href="https://github.com/lemonade-sdk/infinity-arcade/releases/latest/download/InfinityArcade.exe"><img src=img/icon.ico?raw=true alt="Arcade Quick Start"/></a>
</p>

<p align="center">
   Linux: click <a href="#linux-and-windows-devs">this</a>
</p>

## Overview

Infinity Arcade combines the convenience of a ChatGPT-like interface with the concept of a game emulator. Instead of emulating existing games, it uses LLMs to generate completely new games based on your prompts, then lets you play them instantly.

The backend is any **OpenAI-compatible** inference server — the default and recommended choice is [llama-server](https://github.com/ggerganov/llama.cpp) (part of llama.cpp), which runs entirely locally.

## Features

- **llama-server integration**: connects to any OpenAI-compatible server running on `http://localhost:8000` (configurable via `LLAMA_SERVER_URL`).
- **AI Game Generation**: Describe a game concept and watch as an LLM creates a playable Python game.
- **Game Library**: All generated games are saved and can be replayed anytime.
- **Easy Management**: View game source code, copy prompts for remixing, and delete games you don't want with a simple click.

## Installation

### Windows

Navigate to the [Releases page](https://github.com/lemonade-sdk/infinity-arcade/releases), download the .exe, and get started!

### Linux (and Windows Devs)

#### 1. Start llama-server

Infinity Arcade talks to an **OpenAI-compatible HTTP server on port 8000**.
The easiest way to provide one is [llama-server](https://github.com/ggerganov/llama.cpp) from llama.cpp.

**Install llama.cpp** (choose one method):

```bash
# Pre-built release binaries (recommended — grab the right build for your GPU from
# https://github.com/ggerganov/llama.cpp/releases)
#
# Naming guide:
#   *-cuda*        → NVIDIA GPUs (CUDA)
#   *-rocm*        → AMD GPUs (ROCm / hipBLAS)
#   *-vulkan*      → AMD / Intel / any Vulkan-capable GPU (great cross-platform choice)
#   *-cpu*         → CPU-only fallback
curl -L <url-from-releases-page> -o llama.zip
unzip llama.zip

# --- OR build from source ---
git clone https://github.com/ggerganov/llama.cpp
cd llama.cpp

# NVIDIA (CUDA)
cmake -B build -DGGML_CUDA=ON
# AMD (ROCm / hipBLAS) — requires ROCm ≥ 5.6 installed
cmake -B build -DGGML_HIP=ON
# Vulkan — works on AMD, Intel, and NVIDIA; no vendor SDK needed
cmake -B build -DGGML_VULKAN=ON
# CPU-only (no GPU flags)
cmake -B build

cmake --build build --config Release -j$(nproc)
```

> **AMD GPU tip:** Both the ROCm (hipBLAS) and Vulkan backends work well on Radeon cards.
> The Vulkan build is driver-only (no ROCm install required) and can achieve very high
> throughput on RDNA 2/3 hardware — easily 30+ t/s on Qwen3-30B in the right configuration.
> If you have ROCm installed, the hipBLAS build typically squeezes out a bit more performance.

**Download a GGUF model** — any code-capable model works. For example:

```bash
# Qwen3-Coder-30B (recommended, ~18 GB, great quality)
pip install huggingface-hub
huggingface-cli download Qwen/Qwen3-Coder-30B-A3B-GGUF \
    Qwen3-Coder-30B-A3B-Q4_K_M.gguf --local-dir ./models

# Smaller option: Qwen2.5-Coder-7B (~4 GB, fast on CPU)
huggingface-cli download Qwen/Qwen2.5-Coder-7B-Instruct-GGUF \
    qwen2.5-coder-7b-instruct-q4_k_m.gguf --local-dir ./models
```

**Start llama-server** on port 8000:

```bash
# GPU — CUDA, ROCm, or Vulkan build: pass all layers to GPU with -ngl 999
./build/bin/llama-server \
    --model ./models/Qwen3-Coder-30B-A3B-Q4_K_M.gguf \
    --port 8000 \
    --ctx-size 8192 \
    --n-gpu-layers 999

# CPU-only
./build/bin/llama-server \
    --model ./models/qwen2.5-coder-7b-instruct-q4_k_m.gguf \
    --port 8000 \
    --ctx-size 4096
```

You should see `llama server listening at http://0.0.0.0:8000` — leave that terminal running.

#### 2. Install and run Infinity Arcade

From PyPI (recommended):

```bash
pip install infinity-arcade
infinity-arcade
```

From Source:

1. Clone this repository:
   ```bash
   git clone https://github.com/lemonade-sdk/infinity-arcade
   cd infinity-arcade
   ```

2. Install the package:
   ```bash
   pip install -e .
   ```

3. Run it:
   ```bash
   infinity-arcade
   ```

#### Configuration

All settings are controlled via environment variables — no config file needed:

| Variable | Default | Description |
|---|---|---|
| `LLAMA_SERVER_URL` | `http://localhost:8000` | Base URL of the llama-server (or any OpenAI-compatible server) |
| `INFINITY_ARCADE_MODEL` | `Qwen3-Coder-30B.gguf` | Model name passed in API requests |
| `INFINITY_ARCADE_BACKEND` | `llama_server` | Set to `llama_cpp` to load a GGUF file directly (no server needed; see below) |

```bash
# Example: custom server URL and model name
LLAMA_SERVER_URL=http://localhost:8000 \
INFINITY_ARCADE_MODEL=Qwen3-Coder-30B-A3B-Q4_K_M.gguf \
infinity-arcade
```

#### Alternative: Direct GGUF loading (no server)

If you prefer not to run llama-server, install `llama-cpp-python` and let Infinity Arcade load the model file directly:

```bash
pip install infinity-arcade[llama-cpp]
# or: pip install llama-cpp-python

INFINITY_ARCADE_BACKEND=llama_cpp \
INFINITY_ARCADE_MODEL_PATH=/path/to/Qwen3-Coder-30B-A3B-Q4_K_M.gguf \
infinity-arcade
```

Optional tuning variables for the `llama_cpp` backend:

| Variable | Default | Description |
|---|---|---|
| `INFINITY_ARCADE_MODEL_PATH` | value of `INFINITY_ARCADE_MODEL` | Absolute path to the `.gguf` file |
| `LLAMA_N_CTX` | `8192` | Context window size |
| `LLAMA_N_GPU_LAYERS` | `-1` (all) | Layers to offload to GPU (`0` = CPU only) |

## Architecture

### Game Generation

Games are generated with the following constraints:
- Pure Python using the pygame library only.
- No external images, sounds, or asset files.
- Complete and playable with proper game mechanics.
- Proper event handling and game loops.
- Visual appeal using pygame's built-in drawing functions.

> Note: LLMs are imperfect, and may fail to generate the game you asked for or fail to generate a functioning game at all.

### Game Cache

Games are cached under the `.infinity-arcade` folder in your home directory.

```
~/.infinity-arcade/
└── games/
    ├── metadata.json    # Game titles and descriptions
    ├── abc12345.py      # Generated game files
    └── xyz67890.py
```

## Troubleshooting

### "LLM Server Offline" Status
- Make sure `llama-server` is running and listening on port 8000:
  ```bash
  curl http://localhost:8000/health
  # expected: {"status":"ok"}
  ```
- If you're using a different port or host, set `LLAMA_SERVER_URL` before launching:
  ```bash
  LLAMA_SERVER_URL=http://localhost:11434 infinity-arcade  # e.g. Ollama
  ```
- Check the llama-server terminal for error messages (out-of-memory, model load failures, etc.).

### Model name mismatch
The `INFINITY_ARCADE_MODEL` value is sent as-is in the `"model"` field of the API request. Most llama-server builds ignore this field and serve whichever model was loaded at startup, so any value works. If your server is strict about it, set the variable to match:
```bash
INFINITY_ARCADE_MODEL=my-custom-model-name infinity-arcade
```

### Game Won't Launch
- Check the generated code for any syntax errors.
- Try regenerating the game with a more specific prompt.

### Generation Failures
- Try a simpler game concept.
- Make sure your model supports code generation (Qwen-Coder variants work well).
- Check the `infinity-arcade` console output and the llama-server terminal for errors.
- Increase `--ctx-size` in your llama-server launch command if you see context-length errors.

## Examples

Here are some example prompts that work well:

- **Classic Games**: "pong", "tetris", "pacman maze game", "asteroids"
- **Variations**: "snake but food teleports", "breakout with power-ups", "flappy bird in space"
- **Original Ideas**: "catching falling stars", "color matching puzzle", "maze with moving walls"

## Contributing

Contributions are welcome! Feel free to:
- Share interesting game prompts and results by opening an issue!
- Report bugs or request features via GitHub issues.
- Submit pull requests for improvements.


## License and Attribution

This project is licensed under the [MIT license](./LICENSE). It was built with Python with ❤️ for the gaming and LLM communities. It is built on the shoulders of many great open source tools, including llama.cpp, Hugging Face Hub, and OpenAI API.

Most of the code for this project was generated by Claude Sonnet 4.

## Maintainer

This project is maintained by @jeremyfowers.


<!--Copyright (c) 2025 AMD-->
