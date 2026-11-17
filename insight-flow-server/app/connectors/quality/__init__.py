"""General data-quality detect → diagnose → act pipeline."""

from app.connectors.quality.pipeline import run_quality_pipeline
from app.connectors.quality.types import QualityDiagnosis, QualityReport, QualitySignal

__all__ = [
    "QualityDiagnosis",
    "QualityReport",
    "QualitySignal",
    "run_quality_pipeline",
]
