from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


_ALLOWED_HOSTS = {"localhost", "127.0.0.1", "::1"}


@dataclass
class LLMConfig:
    model: str = "llama3.1"
    base_url: str = "http://localhost:11434"
    temperature: float = 0.8
    context_length: int = 8192

    def __post_init__(self) -> None:
        from urllib.parse import urlparse
        parsed = urlparse(self.base_url)
        if parsed.hostname not in _ALLOWED_HOSTS:
            raise ValueError(
                f"base_url must point to a local host ({', '.join(_ALLOWED_HOSTS)}), "
                f"got: {parsed.hostname!r}"
            )


@dataclass
class PiperConfig:
    model: str = "en_US-amy-medium"
    speaker_id: int | None = None


@dataclass
class TTSConfig:
    engine: str = "piper"
    piper: PiperConfig = field(default_factory=PiperConfig)


@dataclass
class AudioConfig:
    device: str | None = None


@dataclass
class PersistenceConfig:
    base_dir: str = "output"

    @staticmethod
    def _safe_name(story_name: str) -> str:
        """Reject story names that could cause path traversal."""
        if not story_name or ".." in story_name or "/" in story_name or "\\" in story_name:
            raise ValueError(f"Invalid story name: {story_name!r}")
        return story_name

    def state_dir(self, story_name: str) -> str:
        return str(Path(self.base_dir) / self._safe_name(story_name) / "state")

    def audio_dir(self, story_name: str) -> str:
        return str(Path(self.base_dir) / self._safe_name(story_name) / "audio")


@dataclass
class CharacterConfig:
    name: str = ""
    description: str = ""


@dataclass
class StoryConfig:
    premise: str | None = None
    tone: str | None = None
    themes: list[str] = field(default_factory=list)
    characters: list[CharacterConfig] = field(default_factory=list)


@dataclass
class AppConfig:
    llm: LLMConfig = field(default_factory=LLMConfig)
    tts: TTSConfig = field(default_factory=TTSConfig)
    audio: AudioConfig = field(default_factory=AudioConfig)
    persistence: PersistenceConfig = field(default_factory=PersistenceConfig)
    story: StoryConfig | None = None


def _unpack_dataclass(cls, data: dict | None):
    """Create a dataclass instance from a dict, ignoring unknown keys."""
    if data is None:
        return cls()
    known_fields = {f.name for f in cls.__dataclass_fields__.values()}
    return cls(**{k: v for k, v in data.items() if k in known_fields})


def load_config(path: str | Path) -> AppConfig:
    """Load configuration from a YAML file."""
    with open(path) as f:
        raw = yaml.safe_load(f) or {}

    llm = _unpack_dataclass(LLMConfig, raw.get("llm"))
    audio = _unpack_dataclass(AudioConfig, raw.get("audio"))
    persistence_raw = raw.get("persistence") or {}
    persistence = PersistenceConfig(
        base_dir=persistence_raw.get("base_dir", "output"),
    )

    # TTS has nested sub-configs
    tts_raw = raw.get("tts") or {}
    piper = _unpack_dataclass(PiperConfig, tts_raw.get("piper"))
    tts = TTSConfig(
        engine=tts_raw.get("engine", "piper"),
        piper=piper,
    )

    # Story config is optional
    story = None
    story_raw = raw.get("story")
    if story_raw:
        characters = [
            _unpack_dataclass(CharacterConfig, c)
            for c in story_raw.get("characters", [])
        ]
        story = StoryConfig(
            premise=story_raw.get("premise"),
            tone=story_raw.get("tone"),
            themes=story_raw.get("themes", []),
            characters=characters,
        )

    return AppConfig(
        llm=llm,
        tts=tts,
        audio=audio,
        persistence=persistence,
        story=story,
    )


def default_config() -> AppConfig:
    """Return a config with all defaults (for interactive mode)."""
    return AppConfig()
