"""Save and load StoryState to/from JSON."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from infinitebabble.story.state import StoryState

log = logging.getLogger(__name__)

STATE_FILENAME = "story_state.json"


def save_state(state: StoryState, state_dir: str | Path) -> Path:
    """Save story state to a JSON file. Returns the path written."""
    state_dir = Path(state_dir)
    state_dir.mkdir(parents=True, exist_ok=True)
    path = state_dir / STATE_FILENAME

    with open(path, "w") as f:
        json.dump(state.to_dict(), f, indent=2)

    log.info("State saved to %s (chapter %d)", path, state.chapter_count)
    return path


def load_state(state_dir: str | Path) -> StoryState | None:
    """Load story state from a JSON file. Returns None if no saved state exists."""
    path = Path(state_dir) / STATE_FILENAME

    if not path.exists():
        return None

    with open(path) as f:
        data = json.load(f)

    state = StoryState.from_dict(data)
    log.info("State loaded from %s (chapter %d)", path, state.chapter_count)
    return state
