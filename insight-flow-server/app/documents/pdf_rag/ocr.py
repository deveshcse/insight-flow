"""Gemini multimodal OCR for PDF pages classified as needs_ocr."""

from __future__ import annotations

import base64
import logging
from dataclasses import dataclass
from typing import Any

from app.core.config import Settings, get_settings
from app.documents.pdf_rag.load_markdown import (
    MIN_PAGE_CHARS,
    classify_page_status,
)
from app.documents.pdf_rag.page_images import render_pdf_pages_png
from app.llm.runtime import env_key_for_provider

logger = logging.getLogger(__name__)

OCR_PROMPT = (
    "Extract all readable text from this PDF page image. "
    "Return Markdown only: preserve headings, lists, and tables when visible. "
    "Do not invent content. If there is no readable text, return an empty string."
)


@dataclass(frozen=True)
class OcrStats:
    attempted: bool
    skipped_reason: str | None
    pages_requested: int
    pages_succeeded: int
    pages_failed: int
    pages_capped: int


def ocr_google_key_available(settings: Settings | None = None) -> bool:
    settings = settings or get_settings()
    return bool(env_key_for_provider("google", settings))


def enrich_pages_with_ocr(
    pdf_bytes: bytes,
    pages: list[dict[str, Any]],
    *,
    settings: Settings | None = None,
) -> OcrStats:
    """OCR needs_ocr pages in place. No-op when disabled, uncapped empty, or no key."""
    settings = settings or get_settings()
    targets = [p for p in pages if p.get("page_status") == "needs_ocr"]
    if not targets:
        return OcrStats(False, "none_needed", 0, 0, 0, 0)
    if not settings.pdf_ocr_enabled:
        return OcrStats(False, "disabled", len(targets), 0, 0, 0)
    if not ocr_google_key_available(settings):
        return OcrStats(False, "missing_google_api_key", len(targets), 0, 0, 0)

    max_pages = max(0, int(settings.pdf_ocr_max_pages))
    capped = max(0, len(targets) - max_pages) if max_pages else 0
    work = targets if max_pages <= 0 else targets[:max_pages]
    page_numbers = [int(p["page_number"]) for p in work]
    images = render_pdf_pages_png(pdf_bytes, page_numbers)

    succeeded = 0
    failed = 0
    for page in work:
        page_number = int(page["page_number"])
        png = images.get(page_number)
        if not png:
            failed += 1
            continue
        text = _ocr_png_bytes(png, settings=settings)
        if not text.strip():
            failed += 1
            continue
        _apply_ocr_text(page, text)
        succeeded += 1

    logger.info(
        "PDF OCR requested=%s succeeded=%s failed=%s capped=%s",
        len(work),
        succeeded,
        failed,
        capped,
    )
    return OcrStats(True, None, len(work), succeeded, failed, capped)


def _apply_ocr_text(page: dict[str, Any], text: str) -> None:
    content = text.strip()
    char_count = len(content.replace(" ", "").replace("\n", ""))
    page_status = classify_page_status(char_count, has_visual_content=True)
    # OCR text that still looks thin stays needs_ocr only if below threshold;
    # treat successful extraction as ok when we have any meaningful chars.
    if char_count >= MIN_PAGE_CHARS:
        page_status = "ok"
    page["content"] = content
    page["char_count"] = char_count
    page["page_status"] = page_status
    page["is_thin"] = page_status != "ok"
    page["ocr_applied"] = True


def _ocr_png_bytes(png_bytes: bytes, *, settings: Settings) -> str:
    from langchain_core.messages import HumanMessage

    from app.llm.provider import get_chat_model

    b64 = base64.standard_b64encode(png_bytes).decode("ascii")
    model = get_chat_model(
        settings=settings,
        provider="google",
        model=(settings.pdf_ocr_model or "").strip() or None,
        temperature=0,
    )
    message = HumanMessage(
        content=[
            {"type": "text", "text": OCR_PROMPT},
            {
                "type": "image_url",
                "image_url": f"data:image/png;base64,{b64}",
            },
        ]
    )
    try:
        response = model.invoke([message])
    except Exception:  # noqa: BLE001 — page-level soft fail
        logger.exception("PDF OCR model call failed")
        return ""
    content = getattr(response, "content", response)
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text") or ""))
        return "\n".join(parts).strip()
    return str(content or "").strip()
