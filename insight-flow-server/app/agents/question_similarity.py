"""Semantic duplicate detection for suggested questions.

Flow:
1. Embed candidate + already-asked questions (Gemini embeddings).
2. Rank nearest neighbors by cosine similarity (semantic search).
3. Near-identical paraphrases short-circuit as duplicates.
4. Borderline neighbors are checked with a tiny LLM same-question judge,
   because metric swaps (income vs expenditure) stay close in embedding space.
"""

from __future__ import annotations

import json
import logging
import math
import re
from dataclasses import dataclass
from typing import Sequence

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.llm.embeddings import get_embeddings
from app.llm.provider import get_chat_model

logger = logging.getLogger(__name__)

_WORD_RE = re.compile(r"[^\w\s]", re.UNICODE)
_SPACE_RE = re.compile(r"\s+")

SAME_QUESTION_SYSTEM = """
You decide whether two analytics questions ask for the SAME underlying answer.

Same = same metric/measure + same subject/entity filters + same time window/intent,
even if wording differs.

Different = different metric (e.g. income vs expenditure), different entity,
different aggregation, different time window, or a new comparison angle.

Return is_duplicate=true only when answering one would substantially repeat the other.
""".strip()


class SameQuestionJudgement(BaseModel):
    is_duplicate: bool = Field(
        description="True if the candidate asks the same thing as a prior question"
    )
    matched_prior: str | None = Field(
        default=None,
        description="The prior question it duplicates, if any",
    )


@dataclass(frozen=True)
class Neighbor:
    question: str
    score: float


def normalize_question(text: str) -> str:
    cleaned = _WORD_RE.sub(" ", (text or "").lower())
    return _SPACE_RE.sub(" ", cleaned).strip()


def cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = 0.0
    norm_a = 0.0
    norm_b = 0.0
    for x, y in zip(a, b, strict=True):
        dot += x * y
        norm_a += x * x
        norm_b += y * y
    if norm_a <= 0.0 or norm_b <= 0.0:
        return 0.0
    return dot / (math.sqrt(norm_a) * math.sqrt(norm_b))


def _exact_or_near_lexical(a: str, b: str) -> bool:
    na = normalize_question(a)
    nb = normalize_question(b)
    if not na or not nb:
        return False
    if na == nb:
        return True
    return len(na) >= 24 and (na in nb or nb in na)


def _embed_for_identity(text: str) -> str:
    # Task hint improves separation slightly for analytics phrasing.
    return f"Analytics question identity:\n{(text or '').strip()}"


def embed_questions(questions: list[str]) -> list[list[float]]:
    cleaned = [q.strip() for q in questions if q and q.strip()]
    if not cleaned:
        return []
    embeddings = get_embeddings()
    return embeddings.embed_documents([_embed_for_identity(q) for q in cleaned])


def semantic_neighbors(
    candidate: str,
    asked: list[str],
    *,
    top_k: int = 5,
    min_score: float = 0.75,
) -> list[Neighbor]:
    """Semantic search: nearest already-asked questions by embedding cosine."""
    priors = [q.strip() for q in asked if q and q.strip()]
    candidate = (candidate or "").strip()
    if not candidate or not priors:
        return []

    # Fast path exact/near-exact.
    exact = [
        Neighbor(question=prior, score=1.0)
        for prior in priors
        if _exact_or_near_lexical(candidate, prior)
    ]
    if exact:
        return exact[:top_k]

    vectors = embed_questions([candidate, *priors])
    if len(vectors) != 1 + len(priors):
        return []

    candidate_vec = vectors[0]
    scored: list[Neighbor] = []
    for prior, vector in zip(priors, vectors[1:], strict=True):
        score = cosine_similarity(candidate_vec, vector)
        if score >= min_score:
            scored.append(Neighbor(question=prior, score=score))
    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:top_k]


def _llm_is_same_question(candidate: str, neighbors: list[str]) -> bool:
    llm = get_chat_model(temperature=0)
    structured = llm.with_structured_output(SameQuestionJudgement)
    result: SameQuestionJudgement = structured.invoke(
        [
            SystemMessage(content=SAME_QUESTION_SYSTEM),
            HumanMessage(
                content=json.dumps(
                    {
                        "candidate": candidate,
                        "prior_questions": neighbors,
                    },
                    default=str,
                )
            ),
        ]
    )
    return bool(result.is_duplicate)


def is_duplicate_question(
    candidate: str,
    asked: list[str],
    *,
    threshold: float | None = None,
) -> bool:
    """True when candidate is the same analytical ask as something already covered."""
    settings = get_settings()
    # High bar for automatic paraphrase rejection without an LLM judge.
    auto_reject = (
        threshold
        if threshold is not None
        else max(float(settings.question_similarity_threshold or 0.82), 0.975)
    )
    try:
        neighbors = semantic_neighbors(candidate, asked, top_k=5, min_score=0.78)
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "Semantic similarity unavailable (%s); using lexical fallback", exc
        )
        return any(_exact_or_near_lexical(candidate, prior) for prior in asked if prior)

    if not neighbors:
        return False

    best = neighbors[0]
    if best.score >= auto_reject or best.score >= 0.99:
        logger.info(
            "Duplicate question blocked by embedding (score=%.3f): %r ~ %r",
            best.score,
            candidate,
            best.question,
        )
        return True

    try:
        duplicate = _llm_is_same_question(
            candidate, [item.question for item in neighbors]
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("Same-question judge failed (%s); using embedding only", exc)
        # Conservative middle ground if judge is down.
        duplicate = best.score >= 0.93

    if duplicate:
        logger.info(
            "Duplicate question blocked by semantic judge (best=%.3f): %r",
            best.score,
            candidate,
        )
    return duplicate
