# Engineer Guide

## How to Run

Install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Profile source data:

```bash
python profiling.py --data-dir data --profiling-dir profiling
```

Run the pipeline:

```bash
python pipeline.py --data-dir data --output-dir output
```

The pipeline writes the strict deliverable CSV to `output/referral_report.csv`.

Run with Docker:

```bash
docker compose up --build referral-pipeline
```

Run tests:

```bash
pytest
```

## Folder Structure

| Path | Purpose |
|---|---|
| `config.py` | Central configuration, final schema, table names, and defaults. |
| `pipeline.py` | Main ETL command-line entry point. |
| `profiling.py` | Profiling command-line entry point. |
| `referral_pipeline/io.py` | CSV loading, column normalization, timestamp parsing, and file writing. |
| `referral_pipeline/transform.py` | Data cleaning, joins, timezone conversion, and feature engineering. |
| `referral_pipeline/fraud_rules.py` | Referral reward business validation logic. |
| `referral_pipeline/profiling_utils.py` | Column-level profiling calculations. |
| `referral_pipeline/validation.py` | Output quality checks. |
| `tests/` | Unit tests for core business logic and output shaping. |
| `docs/` | Business and engineering documentation. |

## Environment Variables

| Variable | Default | Description |
|---|---:|---|
| `DATA_DIR` | `data` | Directory containing source CSV files. |
| `OUTPUT_DIR` | `output` | Directory where the final report is written. |
| `PROFILING_DIR` | `profiling` | Directory where profiling reports are written. |
| `DEFAULT_TIMEZONE` | `Asia/Jakarta` | Fallback timezone when row-level timezone is unavailable. |
| `EXPECTED_OUTPUT_ROWS` | `46` | Required row count for final output. Use `0` only for development or exploratory runs. |
| `LOG_LEVEL` | `INFO` | Logging level. |

## Data Quality Design

- Source column names are normalized to snake_case.
- Common aliases are mapped into canonical names to tolerate reasonable source variation.
- Joins are left joins from `user_referrals`, preserving the fact table grain.
- Potentially one-to-many tables are reduced to one row per referral key before joining.
- Final output columns are enforced in the exact requested order.
- Final output must contain no pandas null values.
- The default row-count validation expects exactly 46 rows.

## Operational Notes

- If the pipeline fails with a row-count error, check whether a join created duplicate referral rows or whether the input fact table is incomplete.
- If the pipeline fails because an input table is missing, verify the seven required CSV names in `data/`.
- If timezone conversion falls back unexpectedly, check whether source timezone values are valid IANA names such as `Asia/Jakarta`.
