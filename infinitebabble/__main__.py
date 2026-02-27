"""CLI entry point for infinitebabble."""

from __future__ import annotations

import argparse
import logging
import re
import sys

from infinitebabble.config import AppConfig, load_config, default_config
from infinitebabble.persistence.store import list_stories, load_state
from infinitebabble.pipeline import run_pipeline
from infinitebabble.story.state import StoryState

TONES = ["mysterious", "dark", "whimsical", "epic", "noir", "comedic", "literary"]


def _slugify(text: str) -> str:
    """Convert text to a filesystem-safe slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    text = text.strip("-")
    return text[:60] or "untitled"


def _story_menu(base_dir: str) -> tuple[str | None, bool]:
    """Present the story selection menu.

    Returns (story_name, is_resume). story_name is None for new stories
    (will be determined after premise is collected).
    """
    stories = list_stories(base_dir)

    if not stories:
        print("No existing stories found. Let's create one!\n")
        return None, False

    print("=== Your Stories ===\n")
    for i, story in enumerate(stories, 1):
        premise = story["premise"]
        if len(premise) > 60:
            premise = premise[:57] + "..."
        print(f"  {i}. {story['name']} — ch.{story['chapter_count']} — {premise}")
    print(f"  {len(stories) + 1}. New story")
    print()

    while True:
        choice = input(f"Choose [1-{len(stories) + 1}]: ").strip()
        if not choice.isdigit():
            continue
        idx = int(choice)
        if 1 <= idx <= len(stories):
            return stories[idx - 1]["name"], True
        if idx == len(stories) + 1:
            return None, False


def _prompt_story_name(premise: str | None) -> str:
    """Prompt for a story name, optionally suggesting one from the premise."""
    suggestion = _slugify(premise) if premise else ""
    if suggestion:
        name = input(f"Story name [{suggestion}]: ").strip()
        return _slugify(name) if name else suggestion
    else:
        while True:
            name = input("Story name: ").strip()
            if name:
                return _slugify(name)


def _prompt_story_params() -> dict:
    """Interactively prompt the user for story parameters."""
    print("=== Infinitebabble Setup ===\n")

    premise = input("Story premise (or Enter for a random one): ").strip()
    if not premise:
        premise = None

    print(f"\nAvailable tones: {', '.join(TONES)}")
    tone = input(f"Tone [{TONES[0]}]: ").strip() or TONES[0]

    themes_input = input("Themes (comma-separated, or Enter to skip): ").strip()
    themes = [t.strip() for t in themes_input.split(",") if t.strip()] if themes_input else []

    characters_input = input("Characters (comma-separated names, or Enter to skip): ").strip()
    characters: dict[str, str] = {}
    if characters_input:
        for name in characters_input.split(","):
            name = name.strip()
            if name:
                desc = input(f"  Describe {name}: ").strip() or name
                characters[name] = desc

    print()
    return {
        "premise": premise,
        "tone": tone,
        "themes": themes,
        "characters": characters,
    }


def _build_story_state(
    config: AppConfig, story_name: str | None, is_resume: bool
) -> tuple[StoryState, str]:
    """Build a StoryState and resolve the story name.

    For resumed stories, story_name must be provided.
    For new stories, story_name may be None (will be prompted after premise).

    Returns (state, story_name).
    """
    if is_resume:
        assert story_name is not None
        state_dir = config.persistence.state_dir(story_name)
        saved = load_state(state_dir)
        if saved:
            print(f"Resuming '{story_name}' from chapter {saved.chapter_count}.\n")
            return saved, story_name
        else:
            print("No saved state found, starting fresh.\n")

    # If story params are in the config, use those
    if config.story:
        state = StoryState(
            premise=config.story.premise or "",
            tone=config.story.tone or "",
            themes=config.story.themes,
            characters={c.name: c.description for c in config.story.characters},
        )
        if not story_name:
            story_name = _prompt_story_name(state.premise or None)
        return state, story_name

    # Otherwise prompt interactively
    params = _prompt_story_params()
    if not story_name:
        story_name = _prompt_story_name(params["premise"])
    state = StoryState(
        premise=params["premise"] or "",
        tone=params["tone"],
        themes=params["themes"],
        characters=params["characters"],
    )
    return state, story_name


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="infinitebabble",
        description="Generate and narrate an infinite audiobook locally.",
    )
    parser.add_argument(
        "--config", "-c",
        help="Path to YAML config file",
    )
    parser.add_argument(
        "--story", "-s",
        help="Story name to resume (skips story menu)",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    )

    if args.config:
        config = load_config(args.config)
    else:
        config = default_config()

    # Determine which story to run
    if args.story:
        story_name: str | None = _slugify(args.story)
        existing = {s["name"] for s in list_stories(config.persistence.base_dir)}
        is_resume = story_name in existing
    else:
        story_name, is_resume = _story_menu(config.persistence.base_dir)

    state, story_name = _build_story_state(config, story_name, is_resume)

    # If no premise was provided, let the LLM surprise us
    if not state.premise:
        state.premise = "Write an original, surprising story in any genre you choose."
        print("No premise given — the LLM will choose the story.\n")

    print(f"Story: {story_name}")
    print(f"Premise: {state.premise}")
    print(f"Tone: {state.tone}")
    if state.themes:
        print(f"Themes: {', '.join(state.themes)}")
    if state.characters:
        print(f"Characters: {', '.join(state.characters.keys())}")
    print()

    run_pipeline(config, state, story_name)


if __name__ == "__main__":
    main()
