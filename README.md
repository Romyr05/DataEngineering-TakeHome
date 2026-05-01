# Referral Fraud Detection Pipeline

A production-style batch ETL project for profiling referral source data, building a unified referral model, and detecting suspicious referral reward outcomes with transparent business rules.

## What This Project Does

1. Loads seven CSV source tables from `data/`.
2. Profiles every table and column into a CSV report.
3. Cleans duplicate rows, standardizes column names, parses timestamps, and normalizes strings.
4. Joins referral, user, status, reward, transaction, and lead data at the `user_referrals` fact-table grain.
5. Converts UTC timestamps into local time using available timezone fields, with a safe fallback.
6. Applies referral reward validation rules to identify legitimate versus suspicious outcomes.
7. Writes the final strict-schema report to `output/referral_report.csv`.

## Architecture

```text
                +-------------------+
                |   data/*.csv      |
                +---------+---------+
                          |
                          v
+----------------+   +----+----+   +-------------------+
| profiling.py   |   | io.py   |   | pipeline.py       |
| column stats   |   | load    |   | orchestration     |
+-------+--------+   +----+----+   +---------+---------+
        |                 |                  |
        v                 v                  v
+----------------+   +-----------+   +-------------------+
| profiling/     |   | transform |   | fraud_rules.py    |
| CSV            |   | joins     |   | validations       |
+----------------+   +-----+-----+   +---------+---------+
                            |                   |
                            +---------+---------+
                                      v
                         +-----------------------+
                         | output/referral_report.csv |
                         +-----------------------+
```

## Project Structure

```text
.
├── config.py
├── pipeline.py
├── profiling.py
├── referral_pipeline/
│   ├── fraud_rules.py
│   ├── io.py
│   ├── logging_utils.py
│   ├── profiling_utils.py
│   ├── transform.py
│   └── validation.py
├── data/
├── output/
├── profiling/
├── docs/
│   ├── business_logic.md
│   ├── data_dictionary.md
│   └── engineer_guide.md
├── tests/
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## Required Input Files

Place these files in `data/`:

- `lead_logs.csv`
- `user_referrals.csv`
- `user_referral_logs.csv`
- `user_logs.csv`
- `user_referral_statuses.csv`
- `referral_rewards.csv`
- `paid_transactions.csv`

`user_referrals` is treated as the fact table. The pipeline preserves this table's row grain and validates that the final report contains exactly 46 rows by default.

## Local Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run profiling:

```bash
python profiling.py --data-dir data --profiling-dir profiling
```

Run the ETL pipeline:

```bash
python pipeline.py --data-dir data --output-dir output
```

This writes the required `output/referral_report.csv`.

Run tests:

```bash
pytest
```

## Docker

Run the pipeline:

```bash
docker compose up --build referral-pipeline
```

Run profiling:

```bash
docker compose up --build profiler
```

The compose file mounts local folders so inputs, outputs, and profiling artifacts persist outside the container.

## Configuration

Environment variables and equivalent CLI arguments are supported:

| Variable | Default | Purpose |
|---|---:|---|
| `DATA_DIR` | `data` | Location of input CSV files |
| `OUTPUT_DIR` | `output` | Location for `referral_report.csv` |
| `PROFILING_DIR` | `profiling` | Location for profiling reports |
| `DEFAULT_TIMEZONE` | `Asia/Jakarta` | Fallback timezone when source timezone is missing |
| `EXPECTED_OUTPUT_ROWS` | `46` | Required final row count. Use `0` to disable in development only |
| `LOG_LEVEL` | `INFO` | Logging verbosity |

## Profiling Output Schema

`profiling/data_profiling_report.csv` contains:

| Column | Meaning |
|---|---|
| `table_name` | Source table being profiled |
| `column_name` | Column name after normalization |
| `data_type` | Pandas data type detected during load |
| `row_count` | Number of rows in the table |
| `null_count` | Number of missing values in the column |
| `null_percent` | Percentage of rows with missing values |
| `distinct_count` | Count of unique non-null values |
| `sample_values` | Up to five example non-null values |
