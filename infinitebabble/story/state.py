from __future__ import annotations

import threading
from dataclasses import dataclass, field


MAX_CHAPTER_SUMMARIES = 20
MAX_CHARACTERS = 50
MAX_PLOT_THREADS = 20
MAX_STRING_LENGTH = 2000


@dataclass
class StoryState:
    """Tracks narrative state across chapters for context management."""

    # Immutable story parameters (from config/user input)
    premise: str = ""
    tone: str = ""
    themes: list[str] = field(default_factory=list)

    # Mutable narrative state (updated after each chapter)
    characters: dict[str, str] = field(default_factory=dict)  # name -> description/status
    world_state: str = ""
    active_plot_threads: list[str] = field(default_factory=list)
    chapter_summaries: list[str] = field(default_factory=list)
    chapter_count: int = 0

    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def to_prompt_context(self) -> str:
        """Render the story state into a bounded string for the LLM prompt."""
        parts = []

        if self.premise:
            parts.append(f"PREMISE: {self.premise}")
        if self.tone:
            parts.append(f"TONE: {self.tone}")
        if self.themes:
            parts.append(f"THEMES: {', '.join(self.themes)}")

        if self.characters:
            char_lines = [f"  - {name}: {desc}" for name, desc in self.characters.items()]
            parts.append("CHARACTERS:\n" + "\n".join(char_lines))

        if self.world_state:
            parts.append(f"WORLD STATE: {self.world_state}")

        if self.active_plot_threads:
            thread_lines = [f"  - {t}" for t in self.active_plot_threads]
            parts.append("ACTIVE PLOT THREADS:\n" + "\n".join(thread_lines))

        if self.chapter_summaries:
            # Show recent summaries with chapter numbers
            start = max(0, len(self.chapter_summaries) - MAX_CHAPTER_SUMMARIES)
            recent = self.chapter_summaries[start:]
            summary_lines = [
                f"  Chapter {start + i + 1}: {s}" for i, s in enumerate(recent)
            ]
            parts.append("RECENT CHAPTER SUMMARIES:\n" + "\n".join(summary_lines))

        return "\n\n".join(parts)

    def apply_delta(self, delta: dict) -> None:
        """Merge a JSON delta from the LLM into the story state.

        Expected delta format:
        {
            "characters": {"Name": "description/status"},
            "world_state": "updated state",
            "active_plot_threads": ["thread1", "thread2"],
            "chapter_summary": "Summary of what happened"
        }
        """
        with self._lock:
            if "characters" in delta and isinstance(delta["characters"], dict):
                for name, desc in delta["characters"].items():
                    self.characters[str(name)[:MAX_STRING_LENGTH]] = str(desc)[:MAX_STRING_LENGTH]
                # Limit total character count
                if len(self.characters) > MAX_CHARACTERS:
                    keys = list(self.characters.keys())
                    for key in keys[:len(keys) - MAX_CHARACTERS]:
                        del self.characters[key]

            if "world_state" in delta and isinstance(delta["world_state"], str):
                self.world_state = delta["world_state"][:MAX_STRING_LENGTH]

            if "active_plot_threads" in delta and isinstance(delta["active_plot_threads"], list):
                self.active_plot_threads = [
                    str(t)[:MAX_STRING_LENGTH] for t in delta["active_plot_threads"][:MAX_PLOT_THREADS]
                ]

            if "chapter_summary" in delta and isinstance(delta["chapter_summary"], str):
                self.chapter_summaries.append(delta["chapter_summary"][:MAX_STRING_LENGTH])
                # Trim to keep only recent summaries
                if len(self.chapter_summaries) > MAX_CHAPTER_SUMMARIES:
                    self.chapter_summaries = self.chapter_summaries[-MAX_CHAPTER_SUMMARIES:]

            self.chapter_count += 1

    def increment_chapter(self) -> None:
        """Advance the chapter counter (used when no state delta was applied)."""
        with self._lock:
            self.chapter_count += 1

    def to_dict(self) -> dict:
        """Serialize to a plain dict for JSON persistence."""
        with self._lock:
            return {
                "premise": self.premise,
                "tone": self.tone,
                "themes": self.themes,
                "characters": self.characters.copy(),
                "world_state": self.world_state,
                "active_plot_threads": self.active_plot_threads.copy(),
                "chapter_summaries": self.chapter_summaries.copy(),
                "chapter_count": self.chapter_count,
            }

    @classmethod
    def from_dict(cls, data: dict) -> StoryState:
        """Deserialize from a plain dict with type validation."""
        premise = data.get("premise", "")
        tone = data.get("tone", "")
        themes = data.get("themes", [])
        characters = data.get("characters", {})
        world_state = data.get("world_state", "")
        active_plot_threads = data.get("active_plot_threads", [])
        chapter_summaries = data.get("chapter_summaries", [])
        chapter_count = data.get("chapter_count", 0)

        return cls(
            premise=str(premise) if isinstance(premise, str) else "",
            tone=str(tone) if isinstance(tone, str) else "",
            themes=[str(t) for t in themes] if isinstance(themes, list) else [],
            characters={str(k): str(v) for k, v in characters.items()} if isinstance(characters, dict) else {},
            world_state=str(world_state) if isinstance(world_state, str) else "",
            active_plot_threads=[str(t) for t in active_plot_threads] if isinstance(active_plot_threads, list) else [],
            chapter_summaries=[str(s) for s in chapter_summaries] if isinstance(chapter_summaries, list) else [],
            chapter_count=int(chapter_count) if isinstance(chapter_count, (int, float)) else 0,
        )
