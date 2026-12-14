# Infinitebabble

Infinitebabble is a locally-running infinite audiobook generator. It uses a local LLM (via [Ollama](https://ollama.ai)) to write story chapters based on user input of things like setting, theme and characters, and a local TTS engine to narrate them aloud. The intent is that the story doesn't end - new chapters are 'written' before the current chapter has finished, so you can effectively generate background noise indefinitely (provided your GPU can keep up).

## Maintenance

Infinitebabble is currently archived, I am not planning to make any changes to it.

## How It Works

1. You provide some story parameters (premise, tone, themes, characters) via prompts when launching Infinitebabble
2. The app generates a chapter using a local LLM through Ollama (I like using llama3.1)
3. A local TTS engine (Piper TTS) narrates the chapter as audio
4. While you listen, the next chapter is already being generated
5. A 'story state' tracks characters, plot threads, and world state to maintain coherence and help reduce LLM drift or lost context (although there are limits, I've found)
6. Repeats forever

## Architecture

- **Pipeline**: Three-thread producer-consumer pattern (generator → TTS → playback) with queue-based buffering so there's no dead air between chapters
- **Story State**: Compressed narrative state (characters, plot threads, chapter summaries) that fits within the LLM's context window regardless of how many chapters have been generated
- **Swappable TTS**: Abstract engine interface with Piper implementation (lightweight, CPU-friendly). Additional engines can be added via the base class.

# Getting Started

## Requirements

- Python 3.11+
- [Ollama](https://ollama.ai) installed and running with a model pulled (e.g. `ollama pull llama3.1`)
- A decent GPU recommended (8GB+ VRAM for LLM + TTS)
- PortAudio (for audio playback via sounddevice)
- Make sure to also grab a voice file to use from https://huggingface.co/rhasspy/piper-voices/tree/main. You need the .onnx and .onnx.json file, place them in the voices folder

## Dependencies

```toml
[project.dependencies]
pyyaml
requests
sounddevice
soundfile
numpy

[project.optional-dependencies]
piper = ["piper-tts"]
```

## Installation

```bash
# Clone the repo
git clone https://github.com/skuzniak-ca/infinitebabble.git
cd infinitebabble

# Install with Piper TTS
pip install -e ".[piper]"
```

## Usage

```bash
# Interactive mode, which shows story menu, then prompts for details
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

## Project Structure

```
infinitebabble/
├── pyproject.toml
├── config.example.yaml
├── README.md
├── infinitebabble/
│   ├── __init__.py
│   ├── __main__.py             # CLI entry point
│   ├── config.py               # YAML config loading → dataclass
│   ├── pipeline.py             # Main threaded orchestration loop
│   ├── story/
│   │   ├── __init__.py
│   │   ├── state.py            # StoryState dataclass (characters, plot, summaries)
│   │   ├── generator.py        # Ollama integration (chapter gen + state update)
│   │   └── prompts.py          # Prompt templates
│   ├── tts/
│   │   ├── __init__.py         # Factory: create_tts_engine()
│   │   ├── base.py             # Abstract TTSEngine interface
│   │   └── piper_engine.py     # Piper implementation
│   ├── audio/
│   │   ├── __init__.py
│   │   └── player.py           # WAV playback via sounddevice
│   └── persistence/
│       ├── __init__.py
│       └── store.py            # Save/load StoryState to JSON
├── voices/                     # Voice model files
└── output/                     # Per-story folders
    └── <story-name>/
        ├── state/story_state.json
        └── audio/
```


## Acknowledgements

Built with assistance from OpenCode.
