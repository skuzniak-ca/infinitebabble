"""CLI entry point for infinitebabble."""

from __future__ import annotations

import argparse
import logging
import sys

from infinitebabble.config import AppConfig, load_config, default_config
from infinitebabble.persistence.store import load_state
from infinitebabble.pipeline import run_pipeline
from infinitebabble.story.state import StoryState

TONES = ["mysterious", "dark", "whimsical", "epic", "noir", "comedic", "literary"]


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


def _build_story_state(config: AppConfig, resume: bool) -> StoryState:
    """Build a StoryState from config or interactive prompts, with resume support."""
    # Try to resume from saved state
    if resume:
        saved = load_state(config.persistence.state_dir)
        if saved:
            print(f"Resuming from chapter {saved.chapter_count}.\n")
            return saved
        else:
            print("No saved state found, starting fresh.\n")

    # If story params are in the config, use those
    if config.story:
        return StoryState(
            premise=config.story.premise or "",
            tone=config.story.tone or "",
            themes=config.story.themes,
            characters={c.name: c.description for c in config.story.characters},
        )

    # Otherwise prompt interactively
    params = _prompt_story_params()
    return StoryState(
        premise=params["premise"] or "",
        tone=params["tone"],
        themes=params["themes"],
        characters=params["characters"],
    )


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
        "--resume", "-r",
        action="store_true",
        help="Resume from saved state if available",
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

    state = _build_story_state(config, args.resume)

    # If no premise was provided, let the LLM surprise us
    if not state.premise:
        state.premise = "Write an original, surprising story in any genre you choose."
        print("No premise given — the LLM will choose the story.\n")

    print(f"Premise: {state.premise}")
    print(f"Tone: {state.tone}")
    if state.themes:
        print(f"Themes: {', '.join(state.themes)}")
    if state.characters:
        print(f"Characters: {', '.join(state.characters.keys())}")
    print()

    run_pipeline(config, state)


if __name__ == "__main__":
    main()
