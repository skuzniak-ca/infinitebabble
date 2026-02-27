"""Prompt templates for chapter generation and story state updates."""

CHAPTER_SYSTEM = """\
You are an expert fiction author writing an ongoing serialized story. \
Write immersive, engaging prose with vivid descriptions and natural dialogue. \
Each chapter should advance the plot, develop characters, and end with a hook \
that makes the reader want to continue.\
"""

CHAPTER_USER = """\
{story_context}

Write Chapter {chapter_number} of the story. \
The chapter should be approximately 800-1200 words. \
Begin with a chapter title on its own line formatted as "Chapter {chapter_number}: [Title]", \
then write the chapter text. \
Do not include any meta-commentary or notes — only the story text.\
"""

UPDATE_SYSTEM = """\
You are a story analyst. Given a chapter of fiction, extract structured updates \
to the narrative state. Respond ONLY with a valid JSON object, no other text.\
"""

UPDATE_USER = """\
Here is the chapter that was just written:

---
{chapter_text}
---

Based on this chapter, provide a JSON object with the following fields:
- "characters": a dict of character names to their current description/status \
(only include characters who appeared or were meaningfully referenced)
- "world_state": a brief description of the current state of the story world
- "active_plot_threads": a list of currently active/unresolved plot threads
- "chapter_summary": a 1-2 sentence summary of what happened in this chapter

Respond with ONLY the JSON object.\
"""


def build_chapter_prompt(story_context: str, chapter_number: int) -> tuple[str, str]:
    """Return (system_prompt, user_prompt) for chapter generation."""
    user = CHAPTER_USER.format(
        story_context=story_context,
        chapter_number=chapter_number,
    )
    return CHAPTER_SYSTEM, user


def build_update_prompt(chapter_text: str) -> tuple[str, str]:
    """Return (system_prompt, user_prompt) for story state extraction."""
    user = UPDATE_USER.format(chapter_text=chapter_text)
    return UPDATE_SYSTEM, user
