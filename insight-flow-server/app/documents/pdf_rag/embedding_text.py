"""Build the text sent to the embedding model (optional heading prefix)."""

from __future__ import annotations

from typing import Any

INCLUDE_HEADING_IN_EMBEDDING = True


def build_embedding_text(
    chunk: dict[str, Any],
    *,
    include_heading: bool | None = None,
) -> str:
    """Format chunk text for embedding; optionally prepend heading path."""
    use_heading = (
        INCLUDE_HEADING_IN_EMBEDDING
        if include_heading is None
        else include_heading
    )
    content = str(chunk.get("content") or "")
    heading = str(chunk.get("heading_path") or "").strip()
    if use_heading and heading:
        return f"Section: {heading}\n\n{content}"
    return content
