"""Command-line entry point for source data profiling."""
from __future__ import annotations

import argparse
from pathlib import Path

from config import Settings
from referral_pipeline import io as pipeline_io
from referral_pipeline.logging_utils import configure_logging
from referral_pipeline.profiling_utils import profile_tables


def parse_args() -> argparse.Namespace:
    """Parse profiling CLI arguments."""
    parser = argparse.ArgumentParser(description="Profile all referral source CSV tables.")
    parser.add_argument("--data-dir", type=Path, default=None, help="Directory containing input CSV files.")
    parser.add_argument("--profiling-dir", type=Path, default=None, help="Directory for profiling outputs.")
    parser.add_argument("--log-level", default=None, help="Python logging level, for example INFO or DEBUG.")
    return parser.parse_args()


def build_settings(args: argparse.Namespace) -> Settings:
    """Build Settings from environment defaults plus CLI overrides."""
    defaults = Settings()
    return Settings(
        data_dir=args.data_dir or defaults.data_dir,
        output_dir=defaults.output_dir,
        profiling_dir=args.profiling_dir or defaults.profiling_dir,
        default_timezone=defaults.default_timezone,
        expected_output_rows=defaults.expected_output_rows,
        log_level=args.log_level or defaults.log_level,
    )


def run_profiling(settings: Settings) -> None:
    """Profile all configured input tables and write a CSV report."""
    tables = pipeline_io.load_all_tables(settings)
    report = profile_tables(tables)
    pipeline_io.write_csv(report, settings.profiling_csv_file)


def main() -> None:
    """Execute profiling from the command line."""
    args = parse_args()
    settings = build_settings(args)
    configure_logging(settings.log_level)
    run_profiling(settings)


if __name__ == "__main__":
    main()
