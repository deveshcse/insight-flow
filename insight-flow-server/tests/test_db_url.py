from app.core.db_url import to_direct_database_url, uses_transaction_pooler


def test_neon_pooler_detection_and_direct_rewrite() -> None:
    pooled = (
        "postgresql://u:p@ep-cool-name-pooler.us-east-2.aws.neon.tech/"
        "neondb?sslmode=require"
    )
    assert uses_transaction_pooler(pooled) is True
    assert to_direct_database_url(pooled) == (
        "postgresql://u:p@ep-cool-name.us-east-2.aws.neon.tech/"
        "neondb?sslmode=require"
    )


def test_legacy_supabase_port_rewrite() -> None:
    pooled = "postgresql://u:p@db.example.com:6543/postgres?sslmode=require"
    assert uses_transaction_pooler(pooled) is True
    assert to_direct_database_url(pooled) == (
        "postgresql://u:p@db.example.com:5432/postgres?sslmode=require"
    )


def test_direct_url_unchanged() -> None:
    direct = "postgresql://u:p@ep-cool-name.us-east-2.aws.neon.tech/neondb"
    assert uses_transaction_pooler(direct) is False
    assert to_direct_database_url(direct) == direct
