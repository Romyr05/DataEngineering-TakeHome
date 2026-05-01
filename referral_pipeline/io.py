"""Input/output utilities for loading source CSVs and writing reports."""
from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Mapping

import pandas as pd

from config import BOOLEAN_COLUMNS, DATETIME_KEYWORDS, TABLE_FILES, TABLE_NAMES, Settings

logger = logging.getLogger(__name__)


def normalize_column_name(column: str) -> str:
    """Convert a raw source column name to lower snake_case."""
    normalized = re.sub(r"[^0-9a-zA-Z]+", "_", str(column).strip())
    normalized = re.sub(r"_+", "_", normalized).strip("_")
    return normalized.lower()


def normalize_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with normalized column names."""
    result = frame.copy()
    result.columns = [normalize_column_name(column) for column in result.columns]
    return result


def is_datetime_column(column: str) -> bool:
    """Infer whether a column should be parsed as a timestamp/date."""
    lower = column.lower()
    if "timezone" in lower or lower in {"date_of_birth", "birth_date"}:
        return False
    return any(keyword in lower for keyword in DATETIME_KEYWORDS)


def parse_datetime_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Parse inferred datetime columns as UTC-aware pandas timestamps."""
    result = frame.copy()
    for column in result.columns:
        if is_datetime_column(column):
            result[column] = pd.to_datetime(result[column], errors="coerce", utc=True)
    return result


def parse_boolean_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Normalize common boolean source columns."""
    result = frame.copy()
    truthy = {"true", "t", "1", "yes", "y"}
    falsy = {"false", "f", "0", "no", "n"}
    for column in BOOLEAN_COLUMNS:
        if column not in result.columns:
            continue
        values = result[column]
        if values.dtype == "bool":
            continue
        lowered = values.astype("string").str.strip().str.lower()
        result[column] = lowered.map(lambda value: True if value in truthy else False if value in falsy else pd.NA)
    return result


def read_csv_table(table_name: str, settings: Settings) -> pd.DataFrame:
    """Read a required source table from the configured data directory."""
    file_name = TABLE_FILES[table_name]
    path = settings.data_dir / file_name
    if not path.exists():
        raise FileNotFoundError(
            f"Missing required input table '{table_name}'. Expected CSV at: {path}"
        )

    logger.info("Loading %s from %s", table_name, path)
    frame = pd.read_csv(path)
    frame = normalize_columns(frame)
    frame = parse_datetime_columns(frame)
    frame = parse_boolean_columns(frame)
    logger.info("Loaded %s rows and %s columns from %s", len(frame), len(frame.columns), table_name)
    return frame


def load_all_tables(settings: Settings) -> dict[str, pd.DataFrame]:
    """Load all required source tables."""
    return {table_name: read_csv_table(table_name, settings) for table_name in TABLE_NAMES}


def ensure_directory(path: Path) -> None:
    """Create a directory when it does not exist."""
    path.mkdir(parents=True, exist_ok=True)


def write_csv(frame: pd.DataFrame, path: Path) -> None:
    """Write a dataframe to CSV."""
    ensure_directory(path.parent)
    frame.to_csv(path, index=False)
    logger.info("Wrote %s rows to %s", len(frame), path)


def write_outputs(frame: pd.DataFrame, settings: Settings) -> None:
    """Persist the final referral report."""
    write_csv(frame, settings.output_file)


def input_paths(settings: Settings) -> Mapping[str, Path]:
    """Return the expected source file paths for documentation and errors."""
    return {table: settings.data_dir / file_name for table, file_name in TABLE_FILES.items()}
