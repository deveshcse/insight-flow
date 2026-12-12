import pytest

from app.connectors.postgres_connector import PostgresConnectorError
from app.connectors.postgres_table_profiler import quote_ident


def test_quote_ident_allows_simple_names() -> None:
    assert quote_ident("customers") == '"customers"'
    assert quote_ident("order_items") == '"order_items"'


def test_quote_ident_rejects_unsafe_names() -> None:
    with pytest.raises(PostgresConnectorError):
        quote_ident('customers"; drop table users; --')
    with pytest.raises(PostgresConnectorError):
        quote_ident("order-items")
