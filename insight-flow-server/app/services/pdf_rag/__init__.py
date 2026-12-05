"""Compatibility shim — prefer ``app.documents.pdf_rag``."""

from app.documents.pdf_rag import *  # noqa: F403
from app.documents.pdf_rag.ingest import index_owned_pdf, run_index_pdf_task
from app.documents.pdf_rag.retrieve import retrieve_chunks

__all__ = ["index_owned_pdf", "run_index_pdf_task", "retrieve_chunks"]
