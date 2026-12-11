"""Small, pure data-quality checks. Each raises DataQualityError on failure.

They work on lists of dicts so they are easy to unit test; wrap or port them to
Spark DataFrames once the logic is settled.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any

Row = dict[str, Any]


class DataQualityError(AssertionError):
    """A data quality rule failed."""


def check_not_empty(rows: Sequence[Row], name: str = "dataset") -> None:
    if not rows:
        raise DataQualityError(f"{name} is empty")


def check_no_nulls(rows: Iterable[Row], columns: Sequence[str]) -> None:
    for i, row in enumerate(rows):
        for col in columns:
            if row.get(col) is None:
                raise DataQualityError(f"Null in column '{col}' at row {i}")


def check_unique(rows: Iterable[Row], keys: Sequence[str]) -> None:
    seen: set[tuple[Any, ...]] = set()
    for row in rows:
        key = tuple(row.get(k) for k in keys)
        if key in seen:
            raise DataQualityError(f"Duplicate key {dict(zip(keys, key, strict=True))}")
        seen.add(key)
