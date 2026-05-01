"""Data quality validations for pipeline outputs."""
from __future__ import annotations

import logging

import pandas as pd

from config import FINAL_COLUMNS, Settings

logger = logging.getLogger(__name__)


def validate_required_tables(tables: dict[str, pd.DataFrame]) -> None:
    """Validate that required source tables were loaded and are not empty."""
    empty_tables = [name for name, frame in tables.items() if frame.empty]
    if empty_tables:
        raise ValueError(f"Required source tables are empty: {', '.join(empty_tables)}")


def validate_final_output(frame: pd.DataFrame, settings: Settings) -> None:
    """Validate final report shape, column order, and null handling."""
    if list(frame.columns) != FINAL_COLUMNS:
        raise ValueError("Final output columns do not match the required strict schema")

    if settings.expected_output_rows > 0 and len(frame) != settings.expected_output_rows:
        raise ValueError(
            f"Final output has {len(frame)} rows; expected {settings.expected_output_rows}. "
            "This usually means the fact-table grain changed during joins or the input data is incomplete."
        )

    if frame.isna().any().any():
        null_counts = frame.isna().sum()
        failing = null_counts[null_counts.gt(0)].to_dict()
        raise ValueError(f"Final output still contains nulls: {failing}")

    logger.info("Final output validation passed")
