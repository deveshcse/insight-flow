from datetime import timedelta
from decimal import Decimal

from app.connectors.postgres_connector import _jsonable


def test_decimal_becomes_float() -> None:
    assert _jsonable(Decimal("12.50")) == 12.5


def test_timedelta_becomes_seconds() -> None:
    assert _jsonable(timedelta(days=2, hours=9, minutes=10)) == (
        2 * 86_400 + 9 * 3_600 + 10 * 60
    )
    assert _jsonable(timedelta(minutes=40)) == 40 * 60
