"""Data profiling utilities."""
from __future__ import annotations

import json
import logging

import pandas as pd

logger = logging.getLogger(__name__)


def sample_values(series: pd.Series, limit: int = 5) -> str:
    """Return JSON-encoded non-null sample values for a column."""
    samples = series.dropna().astype(str).drop_duplicates().head(limit).tolist()
    return json.dumps(samples, ensure_ascii=False)


def profile_table(table_name: str, frame: pd.DataFrame) -> pd.DataFrame:
    """Profile one dataframe at column level."""
    row_count = len(frame)
    rows: list[dict[str, object]] = []
    for column in frame.columns:
        null_count = int(frame[column].isna().sum())
        rows.append(
            {
                "table_name": table_name,
                "column_name": column,
                "data_type": str(frame[column].dtype),
                "row_count": row_count,
                "null_count": null_count,
                "null_percent": round((null_count / row_count * 100), 2) if row_count else 0.0,
                "distinct_count": int(frame[column].nunique(dropna=True)),
                "sample_values": sample_values(frame[column]),
            }
        )
    return pd.DataFrame(rows)


def profile_tables(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Profile all source tables into one report dataframe."""
    logger.info("Profiling %s source tables", len(tables))
    reports = [profile_table(table_name, frame) for table_name, frame in tables.items()]
    if not reports:
        return pd.DataFrame(
            columns=[
                "table_name",
                "column_name",
                "data_type",
                "row_count",
                "null_count",
                "null_percent",
                "distinct_count",
                "sample_values",
            ]
        )
    return pd.concat(reports, ignore_index=True)
