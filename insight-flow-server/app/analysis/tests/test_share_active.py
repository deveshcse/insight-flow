from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from app.analysis.share_repository import is_share_row_active


def test_active_when_not_revoked_or_expired() -> None:
    row = SimpleNamespace(revoked_at=None, expires_at=None)
    assert is_share_row_active(row) is True  # type: ignore[arg-type]


def test_inactive_when_revoked() -> None:
    row = SimpleNamespace(revoked_at=datetime.now(UTC), expires_at=None)
    assert is_share_row_active(row) is False  # type: ignore[arg-type]


def test_inactive_when_expired() -> None:
    past = datetime.now(UTC) - timedelta(hours=1)
    row = SimpleNamespace(revoked_at=None, expires_at=past)
    assert is_share_row_active(row) is False  # type: ignore[arg-type]


def test_active_when_expiry_in_future() -> None:
    future = datetime.now(UTC) + timedelta(hours=1)
    row = SimpleNamespace(revoked_at=None, expires_at=future)
    assert is_share_row_active(row) is True  # type: ignore[arg-type]
