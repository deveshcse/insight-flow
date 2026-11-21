"""Native PDF → Markdown → pgvector RAG (Q&A). OCR / analytics later."""

from app.services.pdf_rag.ingest import index_owned_pdf, run_index_pdf_task
from app.services.pdf_rag.retrieve import retrieve_chunks

__all__ = ["index_owned_pdf", "run_index_pdf_task", "retrieve_chunks"]
