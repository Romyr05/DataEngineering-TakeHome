"""Command-line entry point for the referral fraud detection ETL pipeline."""
from __future__ import annotations

import argparse
from pathlib import Path

from config import Settings
from referral_pipeline import io as pipeline_io
from referral_pipeline.fraud_rules import apply_business_logic
from referral_pipeline.logging_utils import configure_logging
from referral_pipeline.transform import build_referral_model, finalize_output
from referral_pipeline.validation import validate_final_output, validate_required_tables


def parse_args() -> argparse.Namespace:
    """Parse pipeline CLI arguments."""
    parser = argparse.ArgumentParser(description="Build the referral fraud validation report.")
    parser.add_argument("--data-dir", type=Path, default=None, help="Directory containing input CSV files.")
    parser.add_argument("--output-dir", type=Path, default=None, help="Directory for referral_report.csv.")
    parser.add_argument("--default-timezone", default=None, help="Fallback timezone for rows without timezone data.")
    parser.add_argument(
        "--expected-output-rows",
        type=int,
        default=None,
        help="Expected final row count. Set to 0 to disable the row-count check.",
    )
    parser.add_argument("--log-level", default=None, help="Python logging level, for example INFO or DEBUG.")
    return parser.parse_args()


def build_settings(args: argparse.Namespace) -> Settings:
    """Build Settings from environment defaults plus CLI overrides."""
    defaults = Settings()
    return Settings(
        data_dir=args.data_dir or defaults.data_dir,
        output_dir=args.output_dir or defaults.output_dir,
        profiling_dir=defaults.profiling_dir,
        default_timezone=args.default_timezone or defaults.default_timezone,
        expected_output_rows=(
            args.expected_output_rows if args.expected_output_rows is not None else defaults.expected_output_rows
        ),
        log_level=args.log_level or defaults.log_level,
    )


def run_pipeline(settings: Settings) -> None:
    """Run the complete batch ETL pipeline."""
    tables = pipeline_io.load_all_tables(settings)
    validate_required_tables(tables)
    model = build_referral_model(tables, settings)
    model_with_rules = apply_business_logic(model)
    final_report = finalize_output(model_with_rules)
    validate_final_output(final_report, settings)
    pipeline_io.write_outputs(final_report, settings)


def main() -> None:
    """Execute the pipeline from the command line."""
    args = parse_args()
    settings = build_settings(args)
    configure_logging(settings.log_level)
    run_pipeline(settings)


if __name__ == "__main__":
    main()
