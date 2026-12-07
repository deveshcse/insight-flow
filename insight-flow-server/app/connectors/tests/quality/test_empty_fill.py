"""Per-column empty-cell fill policies applied at prep time."""

from __future__ import annotations

import pandas as pd

from app.connectors.csv_prep import prepare_dataframe
from app.connectors.empty_fill import apply_empty_fills, normalize_empty_fill_strategy


def test_normalize_empty_fill_strategy() -> None:
    assert normalize_empty_fill_strategy(None) == "leave"
    assert normalize_empty_fill_strategy("MEAN") == "mean"
    assert normalize_empty_fill_strategy("nope") == "leave"


def test_apply_mean_and_constant_fills() -> None:
    work = pd.DataFrame({"amount": [10.0, None, 30.0], "label": ["a", None, "c"]})
    config = [
        {
            "position": 0,
            "original_name": "amount",
            "display_name": "amount",
            "empty_fill_strategy": "mean",
        },
        {
            "position": 1,
            "original_name": "label",
            "display_name": "label",
            "empty_fill_strategy": "constant",
            "empty_fill_value": "missing",
        },
    ]
    notes: list[str] = []
    filled, notes = apply_empty_fills(work, config, notes)
    assert float(filled["amount"].iloc[1]) == 20.0
    assert filled["label"].iloc[1] == "missing"
    assert any("amount" in n for n in notes)
    assert any("label" in n for n in notes)


def test_other_fill_adds_categorical_label() -> None:
    work = pd.DataFrame({"region": ["east", None, "west"]})
    config = [
        {
            "position": 0,
            "original_name": "region",
            "display_name": "region",
            "empty_fill_strategy": "other",
        }
    ]
    filled, notes = apply_empty_fills(work, config, [])
    assert filled["region"].iloc[1] == "Other"
    assert any("other" in n for n in notes)


def test_ignored_columns_skip_fill() -> None:
    work = pd.DataFrame({"amount": [1.0, None]})
    config = [
        {
            "position": 0,
            "original_name": "amount",
            "display_name": "amount",
            "is_ignored": True,
            "empty_fill_strategy": "zero",
        }
    ]
    filled, notes = apply_empty_fills(work, config, [])
    assert pd.isna(filled["amount"].iloc[1])
    assert notes == []


def test_prepare_dataframe_applies_fills_and_user_context() -> None:
    df = pd.DataFrame({"score": [2.0, None, 4.0]})
    out, profile = prepare_dataframe(
        df,
        column_config=[
            {
                "position": 0,
                "original_name": "score",
                "display_name": "score",
                "empty_fill_strategy": "median",
            }
        ],
        run_quality=False,
        file_profile={"analysis_status": "ready", "data_handling": "ok"},
        user_context="Scores are exam results out of 100.",
    )
    assert float(out["score"].iloc[1]) == 3.0
    assert profile["user_context"] == "Scores are exam results out of 100."
    assert "USER CONTEXT:" in profile["profile_text"]
    assert "exam results" in profile["profile_text"]
