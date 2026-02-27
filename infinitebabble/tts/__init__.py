"""TTS engine factory. Lazy imports so only the chosen engine's deps are needed."""

from __future__ import annotations

from pathlib import Path

from infinitebabble.config import TTSConfig
from infinitebabble.tts.base import TTSEngine


def create_tts_engine(config: TTSConfig, voices_dir: Path | str = "voices") -> TTSEngine:
    """Create a TTS engine based on the config."""
    if config.engine == "piper":
        from infinitebabble.tts.piper_engine import PiperEngine

        return PiperEngine(config.piper, voices_dir)
    elif config.engine == "xtts":
        from infinitebabble.tts.xtts_engine import XTTSEngine

        return XTTSEngine(config.xtts, voices_dir)
    else:
        raise ValueError(f"Unknown TTS engine: {config.engine!r} (expected 'piper' or 'xtts')")
