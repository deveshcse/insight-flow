"""Unit tests for Gemini multimodal PDF OCR enrichment."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from app.documents.pdf_rag.ocr import OcrStats, enrich_pages_with_ocr
from app.documents.pdf_rag.profile import ocr_warning_messages


def _settings(**overrides: object) -> SimpleNamespace:
    base = {
        "pdf_ocr_enabled": True,
        "pdf_ocr_model": "gemini-3.1-flash-lite",
        "pdf_ocr_max_pages": 40,
        "google_api_key": "test-key",
    }
    base.update(overrides)
    return SimpleNamespace(**base)


def test_enrich_pages_skips_when_google_key_missing() -> None:
    pages = [
        {
            "page_number": 1,
            "content": "",
            "char_count": 0,
            "is_thin": True,
            "page_status": "needs_ocr",
        }
    ]
    settings = _settings(google_api_key="")
    with patch(
        "app.documents.pdf_rag.ocr.ocr_google_key_available", return_value=False
    ):
        stats = enrich_pages_with_ocr(b"%PDF", pages, settings=settings)

    assert stats == OcrStats(False, "missing_google_api_key", 1, 0, 0, 0)
    assert pages[0]["page_status"] == "needs_ocr"


def test_enrich_pages_applies_ocr_text_and_marks_ok() -> None:
    pages = [
        {
            "page_number": 2,
            "content": "",
            "char_count": 0,
            "is_thin": True,
            "page_status": "needs_ocr",
        }
    ]
    settings = _settings()
    fake_response = SimpleNamespace(
        content="Quarterly revenue grew fifteen percent year over year."
    )
    fake_model = MagicMock()
    fake_model.invoke.return_value = fake_response

    with (
        patch(
            "app.documents.pdf_rag.ocr.ocr_google_key_available", return_value=True
        ),
        patch(
            "app.documents.pdf_rag.ocr.render_pdf_pages_png",
            return_value={2: b"png-bytes"},
        ),
        patch("app.llm.provider.get_chat_model", return_value=fake_model),
    ):
        stats = enrich_pages_with_ocr(b"%PDF", pages, settings=settings)

    assert stats.attempted is True
    assert stats.pages_succeeded == 1
    assert pages[0]["page_status"] == "ok"
    assert pages[0]["is_thin"] is False
    assert pages[0]["ocr_applied"] is True
    assert "revenue" in pages[0]["content"]


def test_ocr_warning_messages_for_missing_key() -> None:
    stats = OcrStats(False, "missing_google_api_key", 3, 0, 0, 0)
    warnings = ocr_warning_messages(ocr_stats=stats, remaining_needs_ocr=3)
    assert any("GOOGLE_API_KEY" in item for item in warnings)
