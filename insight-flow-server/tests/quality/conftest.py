"""Synthetic CSV fixtures for generic data-quality tests."""

from __future__ import annotations

from io import StringIO

import pandas as pd
import pytest


def _df(csv_text: str) -> pd.DataFrame:
    return pd.read_csv(StringIO(csv_text))


@pytest.fixture
def clean_df() -> pd.DataFrame:
    return _df(
        """id,region,amount,order_date
1,North,10,2024-01-01
2,South,20,2024-01-02
3,East,30,2024-01-03
4,West,40,2024-01-04
"""
    )


@pytest.fixture
def repeated_header_df() -> pd.DataFrame:
    return _df(
        """id,region,amount
1,North,10
id,region,amount
2,South,20
3,East,30
"""
    )


@pytest.fixture
def empty_row_run_df() -> pd.DataFrame:
    return _df(
        """id,region,amount
1,North,10
,,
,,
,,
2,South,20
"""
    )


@pytest.fixture
def stacked_tables_df() -> pd.DataFrame:
    # First table numeric amounts; after a blank gap a second header + shifted layout.
    return _df(
        """entity,period,amount
Alpha,2024-01,10
Beta,2024-01,20
Gamma,2024-01,30
entity,period,amount
Jan,Alpha,10
Feb,Beta,20
"""
    )


@pytest.fixture
def shifted_columns_df() -> pd.DataFrame:
    # Rows 0-2 aligned; rows 3+ values shifted one column (type signature change).
    return pd.DataFrame(
        {
            "a": ["x", "y", "z", "1", "2"],
            "b": ["10", "20", "30", "x", "y"],
            "c": ["2024-01", "2024-02", "2024-03", "10", "20"],
        }
    )


@pytest.fixture
def duplicate_block_df() -> pd.DataFrame:
    rows = []
    for i in range(30):
        rows.append({"id": i % 10, "day": f"2024-01-{(i % 10) + 1:02d}", "amount": (i % 10) * 5})
    # Near-duplicate second block with high key overlap.
    for i in range(30):
        rows.append({"id": i % 10, "day": f"2024-01-{(i % 10) + 1:02d}", "amount": (i % 10) * 5})
    return pd.DataFrame(rows)


@pytest.fixture
def summary_rows_df() -> pd.DataFrame:
    return _df(
        """region,amount
North,10
South,20
East,30
Total,60
"""
    )


@pytest.fixture
def ambiguous_total_name_df() -> pd.DataFrame:
    """Entity contains 'total' but amounts do NOT equal the column sum — keep it."""
    return _df(
        """customer,amount
Acme Corp,10
Beta Inc,20
Total Solutions Ltd,30
Gamma LLC,40
"""
    )


@pytest.fixture
def confirmed_total_df() -> pd.DataFrame:
    return _df(
        """customer,amount
Acme Corp,10
Beta Inc,20
Gamma LLC,30
TOTAL,60
"""
    )


@pytest.fixture
def numeric_as_text_df() -> pd.DataFrame:
    return _df(
        """sku,price
A,"$1,000"
B,"$2,500"
C,"$3,200"
D,4000
"""
    )


@pytest.fixture
def category_variants_df() -> pd.DataFrame:
    return _df(
        """region,amount
North,10
north,20
NORTH,30
South,40
south ,50
"""
    )


@pytest.fixture
def messy_regression_df() -> pd.DataFrame:
    """Fixture-specific messy CSV: stacked tables, stray block, numeric-as-text,
    category variants, summary row, and a near-duplicate trailing block.

    Assert metamorphic properties — not hardcoded business numbers.
    """
    rows: list[dict[str, object]] = []
    # Primary detail block
    for i, region in enumerate(["North", "South", "East", "West", "north", "SOUTH"]):
        rows.append(
            {
                "entity": f"E{i}",
                "region": region,
                "amount": f"${(i + 1) * 100}",
                "period": f"2024-0{(i % 3) + 1}",
            }
        )
    rows.append({"entity": "", "region": "", "amount": "", "period": ""})
    rows.append({"entity": "", "region": "", "amount": "", "period": ""})
    rows.append({"entity": "", "region": "", "amount": "", "period": ""})
    # Repeated header
    rows.append(
        {"entity": "entity", "region": "region", "amount": "amount", "period": "period"}
    )
    # Shifted / stacked stray block (month labels in entity column)
    for month in ["Jan", "Feb", "Mar", "Apr"]:
        rows.append(
            {
                "entity": month,
                "region": "North",
                "amount": "50",
                "period": month,
            }
        )
    # Summary
    rows.append(
        {"entity": "Total", "region": "All", "amount": "$2100", "period": "2024"}
    )
    # Near-duplicate of first six detail keys
    for i, region in enumerate(["North", "South", "East", "West", "north", "SOUTH"]):
        rows.append(
            {
                "entity": f"E{i}",
                "region": region,
                "amount": f"${(i + 1) * 100}",
                "period": f"2024-0{(i % 3) + 1}",
            }
        )
    return pd.DataFrame(rows)
