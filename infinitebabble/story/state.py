from __future__ import annotations

from dataclasses import dataclass, field


MAX_CHAPTER_SUMMARIES = 20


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
        if "characters" in delta and isinstance(delta["characters"], dict):
            self.characters.update(delta["characters"])

        if "world_state" in delta and isinstance(delta["world_state"], str):
            self.world_state = delta["world_state"]

        if "active_plot_threads" in delta and isinstance(delta["active_plot_threads"], list):
            self.active_plot_threads = [str(t) for t in delta["active_plot_threads"]]

        if "chapter_summary" in delta and isinstance(delta["chapter_summary"], str):
            self.chapter_summaries.append(delta["chapter_summary"])
            # Trim to keep only recent summaries
            if len(self.chapter_summaries) > MAX_CHAPTER_SUMMARIES:
                self.chapter_summaries = self.chapter_summaries[-MAX_CHAPTER_SUMMARIES:]

        self.chapter_count += 1

    def to_dict(self) -> dict:
        """Serialize to a plain dict for JSON persistence."""
        return {
            "premise": self.premise,
            "tone": self.tone,
            "themes": self.themes,
            "characters": self.characters,
            "world_state": self.world_state,
            "active_plot_threads": self.active_plot_threads,
            "chapter_summaries": self.chapter_summaries,
            "chapter_count": self.chapter_count,
        }

    @classmethod
    def from_dict(cls, data: dict) -> StoryState:
        """Deserialize from a plain dict."""
        return cls(
            premise=data.get("premise", ""),
            tone=data.get("tone", ""),
            themes=data.get("themes", []),
            characters=data.get("characters", {}),
            world_state=data.get("world_state", ""),
            active_plot_threads=data.get("active_plot_threads", []),
            chapter_summaries=data.get("chapter_summaries", []),
            chapter_count=data.get("chapter_count", 0),
        )
