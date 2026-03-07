"""Save and load StoryState to/from JSON."""

from __future__ import annotations

import json
import logging
import os
import tempfile
from pathlib import Path

from infinitebabble.story.state import StoryState

log = logging.getLogger(__name__)

STATE_FILENAME = "story_state.json"


def list_stories(base_dir: str | Path) -> list[dict]:
    """Scan the base directory for saved stories.

    Returns a list of dicts with keys: name, premise, chapter_count.
    Sorted by most recently modified first.
    """
    base_dir = Path(base_dir)
    stories = []

    if not base_dir.exists():
        return stories

    for entry in sorted(base_dir.iterdir()):
        state_file = entry / "state" / STATE_FILENAME
        if entry.is_dir() and state_file.exists():
            try:
                with open(state_file) as f:
                    data = json.load(f)
                stories.append({
                    "name": entry.name,
                    "premise": data.get("premise", ""),
                    "chapter_count": data.get("chapter_count", 0),
                    "mtime": state_file.stat().st_mtime,
                })
            except (json.JSONDecodeError, OSError):
                log.warning("Skipping corrupt story state: %s", state_file)

    # Most recently modified first
    stories.sort(key=lambda s: s["mtime"], reverse=True)
    for s in stories:
        del s["mtime"]

    return stories


def save_state(state: StoryState, state_dir: str | Path) -> Path:
    """Save story state to a JSON file. Returns the path written."""
    state_dir = Path(state_dir)
    state_dir.mkdir(parents=True, exist_ok=True)
    path = state_dir / STATE_FILENAME

    fd, tmp_path = tempfile.mkstemp(dir=state_dir, suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(state.to_dict(), f, indent=2)
        os.replace(tmp_path, path)
    except BaseException:
        os.unlink(tmp_path)
        raise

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
