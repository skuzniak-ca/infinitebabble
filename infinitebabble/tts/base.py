"""Abstract base class for TTS engines."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path


class TTSEngine(ABC):
    """Interface for text-to-speech engines."""

    @abstractmethod
    def synthesize(self, text: str, output_path: Path) -> Path:
        """Synthesize text to a WAV file.

        Args:
            text: The text to synthesize.
            output_path: Where to write the WAV file.

        Returns:
            The path to the written WAV file.
        """

    @abstractmethod
    def shutdown(self) -> None:
        """Release any resources held by the engine."""
