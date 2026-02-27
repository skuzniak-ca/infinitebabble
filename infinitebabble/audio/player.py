"""WAV audio playback via sounddevice."""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import sounddevice as sd
import soundfile as sf

from infinitebabble.config import AudioConfig

# Silence prepended to avoid audio device clipping the start
LEAD_IN_SECONDS = 0.5

log = logging.getLogger(__name__)


class AudioPlayer:
    """Plays WAV files through the system audio device."""

    def __init__(self, config: AudioConfig):
        self._device = config.device

    def play(self, wav_path: Path) -> None:
        """Play a WAV file, blocking until playback completes."""
        wav_path = Path(wav_path)
        data, samplerate = sf.read(wav_path)

        # Prepend short silence so the audio device has time to initialize
        silence_samples = int(samplerate * LEAD_IN_SECONDS)
        if data.ndim == 1:
            silence = np.zeros(silence_samples, dtype=data.dtype)
        else:
            silence = np.zeros((silence_samples, data.shape[1]), dtype=data.dtype)
        data = np.concatenate([silence, data])

        log.info("Playing %s (%d samples, %d Hz)", wav_path.name, len(data), samplerate)
        sd.play(data, samplerate, device=self._device)
        sd.wait()

    def stop(self) -> None:
        """Stop any currently playing audio."""
        sd.stop()
