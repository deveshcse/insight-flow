"""Compatibility shim — prefer ``app.reports.models``."""

from app.reports.models import Report, ReportItem

__all__ = ["Report", "ReportItem"]
