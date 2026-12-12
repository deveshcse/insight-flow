from app.agents.hitl import needs_hitl_interrupt
from app.core.config import get_settings


def test_under_threshold_skips_hitl(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "hitl_enabled", True)
    monkeypatch.setattr(settings, "hitl_row_threshold", 25_000)
    state = {
        "frames": [
            {
                "filename": "small.csv",
                "alias": "df",
                "prep_profile": {"shape": [100, 3]},
            }
        ],
        "auto_approve_hitl": False,
    }
    assert needs_hitl_interrupt(state) is False


def test_over_threshold_requires_hitl(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "hitl_enabled", True)
    monkeypatch.setattr(settings, "hitl_row_threshold", 25_000)
    state = {
        "frames": [
            {
                "filename": "big.csv",
                "alias": "df",
                "prep_profile": {"shape": [50_000, 3]},
            }
        ],
        "auto_approve_hitl": False,
    }
    assert needs_hitl_interrupt(state) is True
