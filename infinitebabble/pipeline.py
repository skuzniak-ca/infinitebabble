"""Three-thread pipeline: generator → TTS → playback."""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass
from pathlib import Path
from queue import Queue

from infinitebabble.audio.player import AudioPlayer
from infinitebabble.config import AppConfig
from infinitebabble.persistence.store import save_state
from infinitebabble.story.generator import generate_chapter, extract_state_delta, GenerationError
from infinitebabble.story.state import StoryState
from infinitebabble.tts import create_tts_engine
from infinitebabble.tts.base import TTSEngine

log = logging.getLogger(__name__)

# Sentinel value to signal threads to shut down
_STOP = object()


@dataclass
class ChapterItem:
    """Passed from generator thread to TTS thread."""
    chapter_number: int
    text: str
    delta: dict | None


@dataclass
class AudioItem:
    """Passed from TTS thread to playback (main thread)."""
    chapter_number: int
    wav_path: Path
    delta: dict | None


def _generator_thread(
    config: AppConfig,
    state: StoryState,
    chapter_queue: Queue,
    stop_event: threading.Event,
) -> None:
    """Generates chapters and pushes them to the chapter queue."""
    while not stop_event.is_set():
        chapter_number = state.chapter_count + 1
        try:
            text = generate_chapter(config.llm, state)
        except GenerationError:
            log.exception("Chapter generation failed, stopping")
            stop_event.set()
            break

        delta = extract_state_delta(config.llm, text)

        item = ChapterItem(chapter_number=chapter_number, text=text, delta=delta)

        # Apply delta here so the next chapter prompt has updated context
        if delta:
            state.apply_delta(delta)
            log.info("Story state updated (chapter %d)", state.chapter_count)
        else:
            with state._lock:
                state.chapter_count += 1
            log.warning("Skipped state update for chapter %d", state.chapter_count)

        try:
            chapter_queue.put(item, timeout=1.0)
        except Exception:
            # Queue full and we're shutting down
            if stop_event.is_set():
                break
            continue

    chapter_queue.put(_STOP)


def _tts_thread(
    tts_engine: TTSEngine,
    audio_dir: Path,
    chapter_queue: Queue,
    audio_queue: Queue,
    stop_event: threading.Event,
) -> None:
    """Synthesizes chapters to WAV and pushes them to the audio queue."""
    while not stop_event.is_set():
        try:
            item = chapter_queue.get(timeout=1.0)
        except Exception:
            continue

        if item is _STOP:
            break

        wav_path = audio_dir / f"chapter_{item.chapter_number:04d}.wav"
        try:
            tts_engine.synthesize(item.text, wav_path)
        except Exception:
            log.exception("TTS failed for chapter %d, skipping", item.chapter_number)
            continue

        audio_item = AudioItem(
            chapter_number=item.chapter_number,
            wav_path=wav_path,
            delta=item.delta,
        )
        try:
            audio_queue.put(audio_item, timeout=1.0)
        except Exception:
            if stop_event.is_set():
                break
            continue

    audio_queue.put(_STOP)


def run_pipeline(config: AppConfig, state: StoryState, story_name: str) -> None:
    """Run the three-thread pipeline until stopped.

    Blocks on the main thread for audio playback.
    Call stop_event.set() or send KeyboardInterrupt to shut down gracefully.
    """
    audio_dir = Path(config.persistence.audio_dir(story_name))
    audio_dir.mkdir(parents=True, exist_ok=True)

    chapter_queue: Queue = Queue(maxsize=2)
    audio_queue: Queue = Queue(maxsize=2)
    stop_event = threading.Event()

    tts_engine = create_tts_engine(config.tts)
    player = AudioPlayer(config.audio)

    gen_thread = threading.Thread(
        target=_generator_thread,
        args=(config, state, chapter_queue, stop_event),
        name="generator",
        daemon=True,
    )
    synth_thread = threading.Thread(
        target=_tts_thread,
        args=(tts_engine, audio_dir, chapter_queue, audio_queue, stop_event),
        name="tts",
        daemon=True,
    )

    gen_thread.start()
    synth_thread.start()

    print("Pipeline started. Press Ctrl+C to stop.\n")

    try:
        while True:
            try:
                item = audio_queue.get(timeout=1.0)
            except Exception:
                if stop_event.is_set():
                    break
                continue

            if item is _STOP:
                break

            # Print chapter info for user visibility
            print(f"--- Now playing Chapter {item.chapter_number} ---\n")

            player.play(item.wav_path)

            # Clean up WAV file after playback
            try:
                item.wav_path.unlink()
                log.debug("Deleted %s", item.wav_path)
            except OSError:
                log.warning("Failed to delete %s", item.wav_path)

            # Save state after each chapter completes
            save_state(state, config.persistence.state_dir(story_name))

    except KeyboardInterrupt:
        print("\n\nShutting down gracefully...")
        stop_event.set()

    # Save final state and clean up
    save_state(state, config.persistence.state_dir(story_name))
    player.stop()
    gen_thread.join(timeout=5.0)
    synth_thread.join(timeout=5.0)
    tts_engine.shutdown()

    print("Pipeline stopped.")
