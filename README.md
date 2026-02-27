# infinitebabble

Infinitebabble is a locally-running infinite audiobook generator. It uses a local LLM (via [Ollama](https://ollama.ai)) to write story chapters based on your input, and a local TTS engine to narrate them aloud. The story never ends — new chapters are generated just-in-time while the current one is being read.

Everything runs on your machine. No external APIs, no cloud services.

## How It Works

1. You provide story parameters (premise, tone, themes, characters) via interactive prompts at startup
2. The app generates a chapter using a local LLM through Ollama
3. A local TTS engine narrates the chapter as audio
4. While you listen, the next chapter is already being generated and synthesized
5. A "story state" tracks characters, plot threads, and world state to maintain coherence
6. Repeat forever

## Architecture

- **Pipeline**: Three-thread producer-consumer pattern (generator → TTS → playback) with queue-based buffering so there's no dead air between chapters
- **Story State**: Compressed narrative state (characters, plot threads, chapter summaries) that fits within the LLM's context window regardless of how many chapters have been generated
- **Swappable TTS**: Abstract engine interface with Piper implementation (lightweight, CPU-friendly). Additional engines can be added via the base class.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the full design document.

## Requirements

- Python 3.11+
- [Ollama](https://ollama.ai) installed and running with a model pulled (e.g. `ollama pull llama3.1`)
- A decent GPU recommended (8GB+ VRAM for LLM + TTS)
- PortAudio (for audio playback via sounddevice)

## Installation

```bash
# Clone the repo
git clone <repo-url>
cd infinitebabble

# Install with Piper TTS
pip install -e ".[piper]"
```

## Usage

```bash
# Interactive mode — shows story menu, then prompts for details
python -m infinitebabble

# Resume a specific story by name (skips the menu)
python -m infinitebabble --story cyberpunk-detective

# Use a config file
python -m infinitebabble --config config.yaml

# Copy the example config to get started
cp config.example.yaml config.yaml
```

### Multiple Stories

Each story is saved in its own folder under `output/`:

```
output/
├── cyberpunk-detective/
│   ├── state/story_state.json
│   └── audio/
├── fantasy-quest/
│   ├── state/story_state.json
│   └── audio/
```

On startup, the app shows a menu of your existing stories to resume, or you can start a new one. New stories auto-suggest a folder name from your premise.

## Project Status

This project is in active development. The core pipeline (story generation, TTS, and audio playback) is functional. See [ARCHITECTURE.md](ARCHITECTURE.md) for the full design document.
