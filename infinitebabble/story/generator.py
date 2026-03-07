"""Ollama integration for chapter generation and story state updates."""

from __future__ import annotations

import json
import logging

import requests

from infinitebabble.config import LLMConfig
from infinitebabble.story.prompts import build_chapter_prompt, build_update_prompt
from infinitebabble.story.state import StoryState

log = logging.getLogger(__name__)


class GenerationError(Exception):
    """Raised when chapter generation fails."""


def _ollama_chat(config: LLMConfig, system: str, user: str) -> str:
    """Send a chat completion request to Ollama and return the response text."""
    url = f"{config.base_url}/api/chat"
    payload = {
        "model": config.model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "stream": False,
        "options": {
            "temperature": config.temperature,
            "num_ctx": config.context_length,
        },
    }

    resp = requests.post(url, json=payload, timeout=300)
    resp.raise_for_status()
    return resp.json()["message"]["content"]


def generate_chapter(config: LLMConfig, state: StoryState) -> str:
    """Generate the next chapter using the current story state.

    Returns the chapter text.
    Raises GenerationError if the LLM call fails.
    """
    chapter_number = state.chapter_count + 1
    context = state.to_prompt_context()
    system, user = build_chapter_prompt(context, chapter_number)

    log.info("Generating chapter %d...", chapter_number)

    try:
        chapter_text = _ollama_chat(config, system, user)
    except requests.RequestException as e:
        raise GenerationError(f"Failed to generate chapter {chapter_number}: {e}") from e

    log.info("Chapter %d generated (%d chars)", chapter_number, len(chapter_text))
    return chapter_text


def extract_state_delta(config: LLMConfig, chapter_text: str) -> dict | None:
    """Ask the LLM to extract a story state delta from the chapter.

    Returns the parsed delta dict, or None if parsing fails.
    """
    system, user = build_update_prompt(chapter_text)

    try:
        raw = _ollama_chat(config, system, user)
    except requests.RequestException:
        log.warning("Failed to call LLM for state update, skipping")
        return None

    # Try to parse JSON from the response — the LLM may wrap it in markdown fences
    text = raw.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        # Strip opening fence (possibly with language tag) and closing fence
        lines = [l for l in lines if not l.strip().startswith("```")]
        text = "\n".join(lines)

    try:
        delta = json.loads(text)
    except json.JSONDecodeError:
        log.warning("Failed to parse state delta as JSON, skipping. Raw: %s", text[:200])
        return None

    if not isinstance(delta, dict):
        log.warning("State delta is not a dict, skipping")
        return None

    return delta


def generate_and_update(config: LLMConfig, state: StoryState) -> str:
    """Generate a chapter and update story state. Returns the chapter text.

    This is the main two-call pattern:
    1. Generate chapter text
    2. Extract state delta and apply it

    If the state update fails, the chapter is still returned — we just
    skip the update and log a warning.
    """
    chapter_text = generate_chapter(config, state)

    delta = extract_state_delta(config, chapter_text)
    if delta:
        state.apply_delta(delta)
        log.info("Story state updated (chapter %d)", state.chapter_count)
    else:
        # Still increment chapter count even if delta extraction failed
        with state._lock:
            state.chapter_count += 1
        log.warning("Skipped state update for chapter %d", state.chapter_count)

    return chapter_text
