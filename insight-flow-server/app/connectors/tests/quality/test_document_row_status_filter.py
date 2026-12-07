"""Keep/ignore membership for GET /rows?status= must match filter counts."""

from __future__ import annotations

from app.connectors.structure_profile import row_in_ranges


def _membership(
    total: int,
    usable: list[dict[str, int]],
    ignored: list[dict[str, int]],
) -> tuple[list[bool], int, int]:
    if not usable and not ignored and total:
        usable = [{"start": 0, "end": total}]

    def _is_ignore(idx: int) -> bool:
        return bool(
            row_in_ranges(idx, ignored)
            or (usable and not row_in_ranges(idx, usable))
        )

    flags = [_is_ignore(i) for i in range(total)]
    ignored_n = sum(1 for flag in flags if flag)
    kept = total - ignored_n
    return flags, kept, ignored_n


def test_status_filter_counts_include_usable_gaps() -> None:
    """Usable short + empty ignored still yields ignore rows (and matching counts)."""
    flags, kept, ignored_n = _membership(
        100,
        usable=[{"start": 0, "end": 90}],
        ignored=[],
    )
    matching_ignore = [i for i, flag in enumerate(flags) if flag]
    matching_keep = [i for i, flag in enumerate(flags) if not flag]
    assert ignored_n == 10
    assert kept == 90
    assert matching_ignore == list(range(90, 100))
    assert matching_keep == list(range(0, 90))


def test_status_filter_partitioned_ranges() -> None:
    flags, kept, ignored_n = _membership(
        100,
        usable=[{"start": 0, "end": 90}],
        ignored=[{"start": 90, "end": 100}],
    )
    assert kept == 90
    assert ignored_n == 10
    assert [i for i, flag in enumerate(flags) if flag] == list(range(90, 100))


def test_status_filter_ignored_wins_on_overlap() -> None:
    flags, kept, ignored_n = _membership(
        100,
        usable=[{"start": 0, "end": 100}],
        ignored=[{"start": 90, "end": 100}],
    )
    assert ignored_n == 10
    assert kept == 90
    assert all(flags[i] for i in range(90, 100))
    assert not any(flags[i] for i in range(0, 90))
