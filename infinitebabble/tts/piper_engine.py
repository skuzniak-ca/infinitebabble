"""Piper TTS engine implementation."""

from __future__ import annotations

import logging
import wave
from pathlib import Path

from infinitebabble.config import PiperConfig
from infinitebabble.tts.base import TTSEngine

log = logging.getLogger(__name__)


class PiperEngine(TTSEngine):
    """TTS engine using Piper (lightweight, CPU-friendly)."""

    def __init__(self, config: PiperConfig, voices_dir: Path | str = "voices"):
        from piper import PiperVoice

        voices_dir = Path(voices_dir)
        model_path = voices_dir / f"{config.model}.onnx"

        if not model_path.exists():
            raise FileNotFoundError(
                f"Piper voice model not found: {model_path}\n"
                f"Download it with: python3 -m piper.download --voice {config.model} --output-dir {voices_dir}"
            )

        log.info("Loading Piper voice: %s", model_path)
        self._voice = PiperVoice.load(str(model_path))

        # Set speaker ID for multi-speaker models
        self._syn_config = None
        if config.speaker_id is not None:
            from piper.config import SynthesisConfig

            self._syn_config = SynthesisConfig(speaker_id=config.speaker_id)

    def synthesize(self, text: str, output_path: Path) -> Path:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with wave.open(str(output_path), "wb") as wav_file:
            self._voice.synthesize_wav(text, wav_file, syn_config=self._syn_config)

        log.info("Synthesized %d chars -> %s", len(text), output_path)
        return output_path

    def shutdown(self) -> None:
        self._voice = None
