"""Runtime configuration for the referral fraud detection pipeline."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


TABLE_NAMES: tuple[str, ...] = (
    "lead_logs",
    "user_referrals",
    "user_referral_logs",
    "user_logs",
    "user_referral_statuses",
    "referral_rewards",
    "paid_transactions",
)

TABLE_FILES: dict[str, str] = {table: f"{table}.csv" for table in TABLE_NAMES}

FINAL_COLUMNS: list[str] = [
    "referral_details_id",
    "referral_id",
    "referral_source",
    "referral_source_category",
    "referral_at",
    "referrer_id",
    "referrer_name",
    "referrer_phone_number",
    "referrer_homeclub",
    "referee_id",
    "referee_name",
    "referee_phone",
    "referral_status",
    "num_reward_days",
    "transaction_id",
    "transaction_status",
    "transaction_at",
    "transaction_location",
    "transaction_type",
    "updated_at",
    "reward_granted_at",
    "is_business_logic_valid",
]

DATETIME_KEYWORDS: tuple[str, ...] = ("_at", "_date", "date", "timestamp")
BOOLEAN_COLUMNS: tuple[str, ...] = ("is_deleted",)


@dataclass(frozen=True)
class Settings:
    """Configuration loaded from environment variables and CLI overrides."""

    data_dir: Path = field(default_factory=lambda: Path(os.getenv("DATA_DIR", "data")))
    output_dir: Path = field(default_factory=lambda: Path(os.getenv("OUTPUT_DIR", "output")))
    profiling_dir: Path = field(default_factory=lambda: Path(os.getenv("PROFILING_DIR", "profiling")))
    default_timezone: str = os.getenv("DEFAULT_TIMEZONE", "Asia/Jakarta")
    expected_output_rows: int = int(os.getenv("EXPECTED_OUTPUT_ROWS", "46"))
    log_level: str = os.getenv("LOG_LEVEL", "INFO")

    @property
    def output_file(self) -> Path:
        return self.output_dir / "referral_report.csv"

    @property
    def profiling_csv_file(self) -> Path:
        return self.profiling_dir / "data_profiling_report.csv"
