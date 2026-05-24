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
    try:
        return resp.json()["message"]["content"]
    except (ValueError, KeyError, TypeError) as e:
        raise GenerationError(f"Unexpected response shape from Ollama: {e}") from e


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
    except (requests.RequestException, GenerationError):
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
