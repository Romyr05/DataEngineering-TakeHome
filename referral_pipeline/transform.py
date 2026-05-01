"""Cleaning, joining, timezone conversion, and feature engineering logic."""
from __future__ import annotations

import logging
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import pandas as pd

from config import FINAL_COLUMNS, Settings

logger = logging.getLogger(__name__)

ID_COLUMNS = {"referral_details_id", "referral_id", "referrer_id", "referee_id", "transaction_id"}
PROTECTED_STRING_TOKENS = ("id", "phone", "email", "timezone")
TIMESTAMP_COLUMNS = (
    "referral_at",
    "transaction_at",
    "updated_at",
    "reward_granted_at",
    "membership_expired_date",
)


def apply_table_aliases(table_name: str, frame: pd.DataFrame) -> pd.DataFrame:
    """Map common source aliases into canonical column names used by the pipeline."""
    result = frame.copy()

    def rename_if_present(source: str, target: str) -> None:
        if source in result.columns and target not in result.columns:
            result.rename(columns={source: target}, inplace=True)

    if table_name == "user_referrals":
        for alias in ("referral_detail_id", "user_referral_id", "id"):
            rename_if_present(alias, "referral_details_id")
        rename_if_present("created_at", "referral_at")
        rename_if_present("source", "referral_source")
        rename_if_present("status_id", "referral_status_id")
        rename_if_present("user_referral_status_id", "referral_status_id")
        rename_if_present("user_id", "referee_id")
        rename_if_present("referred_user_id", "referee_id")
        rename_if_present("referred_by_user_id", "referrer_id")

    if table_name == "user_referral_logs":
        rename_if_present("user_referral_id", "referral_id")
        rename_if_present("status_id", "referral_status_id")
        rename_if_present("status", "referral_status")
        rename_if_present("source_transaction_id", "transaction_id")
        if "created_at" in result.columns and "is_reward_granted" in result.columns:
            reward_granted = result["is_reward_granted"].fillna(False).astype(bool)
            result["reward_granted_at"] = result["created_at"].where(reward_granted)
        rename_if_present("created_at", "updated_at")

    if table_name == "user_logs":
        for alias in ("id", "member_id"):
            rename_if_present(alias, "user_id")
        rename_if_present("name", "user_name")
        rename_if_present("full_name", "user_name")
        rename_if_present("phone", "phone_number")
        rename_if_present("mobile_phone", "phone_number")
        rename_if_present("home_club", "homeclub")
        rename_if_present("club", "homeclub")
        rename_if_present("timezone_homeclub", "timezone")
        rename_if_present("expired_date", "membership_expired_date")
        rename_if_present("membership_expires_at", "membership_expired_date")

    if table_name == "user_referral_statuses":
        for alias in ("id", "status_id"):
            rename_if_present(alias, "referral_status_id")
        rename_if_present("name", "referral_status")
        rename_if_present("status", "referral_status")
        rename_if_present("description", "referral_status")

    if table_name == "referral_rewards":
        rename_if_present("id", "referral_reward_id")
        rename_if_present("value", "reward_value")
        rename_if_present("amount", "reward_value")
        rename_if_present("days", "num_reward_days")
        rename_if_present("reward_days", "num_reward_days")
        rename_if_present("granted_at", "reward_granted_at")
        if "reward_value" not in result.columns and "num_reward_days" in result.columns:
            result["reward_value"] = result["num_reward_days"]

    if table_name == "paid_transactions":
        for alias in ("id", "paid_transaction_id"):
            rename_if_present(alias, "transaction_id")
        rename_if_present("status", "transaction_status")
        rename_if_present("paid_at", "transaction_at")
        rename_if_present("created_at", "transaction_at")
        rename_if_present("location", "transaction_location")
        rename_if_present("club", "transaction_location")
        rename_if_present("homeclub", "transaction_location")
        rename_if_present("timezone_transaction", "transaction_timezone")
        rename_if_present("type", "transaction_type")

    if table_name == "lead_logs":
        rename_if_present("id", "lead_id")
        rename_if_present("category", "source_category")
        rename_if_present("timezone_location", "timezone")

    return result


def clean_tables(tables: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Apply table-level cleaning before joins."""
    cleaned: dict[str, pd.DataFrame] = {}
    for table_name, frame in tables.items():
        canonical = apply_table_aliases(table_name, frame)
        before = len(canonical)
        canonical = canonical.drop_duplicates().reset_index(drop=True)
        canonical = standardize_string_values(canonical)
        cleaned[table_name] = canonical
        logger.info("Cleaned %s: removed %s duplicate rows", table_name, before - len(canonical))
    return cleaned


def standardize_string_values(frame: pd.DataFrame) -> pd.DataFrame:
    """Trim strings, title-case descriptive text, and keep homeclub uppercase.

    Identifier, phone, email, and timezone fields are intentionally not recased so
    joins and contact values remain exact.
    """
    result = frame.copy()
    for column in result.columns:
        if not (pd.api.types.is_object_dtype(result[column]) or pd.api.types.is_string_dtype(result[column])):
            continue
        series = result[column].astype("string").str.strip()
        lower_column = column.lower()
        if "homeclub" in lower_column or lower_column.endswith("_club"):
            result[column] = series.str.upper()
        elif any(token in lower_column for token in PROTECTED_STRING_TOKENS):
            result[column] = series
        else:
            result[column] = series.str.title()
    return result


def latest_by_key(frame: pd.DataFrame, key: str, timestamp_candidates: tuple[str, ...]) -> pd.DataFrame:
    """Collapse a table to the latest row per key to protect fact-table grain."""
    if frame.empty or key not in frame.columns:
        return frame.copy()
    sort_columns = [column for column in timestamp_candidates if column in frame.columns]
    result = frame.copy()
    if sort_columns:
        result = result.sort_values(sort_columns)
    return result.drop_duplicates(subset=[key], keep="last")


def first_existing(columns: list[str] | tuple[str, ...], frame: pd.DataFrame) -> str | None:
    """Return the first column that exists in a dataframe."""
    return next((column for column in columns if column in frame.columns), None)


def first_common_key(left: pd.DataFrame, right: pd.DataFrame, candidates: tuple[str, ...]) -> str | None:
    """Find the first candidate join key present in both dataframes."""
    return next((key for key in candidates if key in left.columns and key in right.columns), None)


def coalesce_columns(frame: pd.DataFrame, column: str, fallback_column: str) -> pd.DataFrame:
    """Coalesce fallback values into a primary column and drop the fallback."""
    result = frame.copy()
    if fallback_column not in result.columns:
        return result
    if column in result.columns:
        result[column] = result[column].combine_first(result[fallback_column])
    else:
        result[column] = result[fallback_column]
    return result.drop(columns=[fallback_column])


def aggregate_rewards(rewards: pd.DataFrame, key: str) -> pd.DataFrame:
    """Aggregate reward rows to one row per referral key."""
    if rewards.empty or key not in rewards.columns:
        return rewards.copy()

    aggregations: dict[str, str] = {}
    for numeric_column in ("reward_value", "num_reward_days"):
        if numeric_column in rewards.columns:
            rewards[numeric_column] = extract_first_number(rewards[numeric_column])
            aggregations[numeric_column] = "sum"
    if "reward_granted_at" in rewards.columns:
        aggregations["reward_granted_at"] = "max"
    if "transaction_id" in rewards.columns:
        aggregations["transaction_id"] = "last"

    if not aggregations:
        return rewards.drop_duplicates(subset=[key], keep="last")
    return rewards.groupby(key, dropna=False, as_index=False).agg(aggregations)


def extract_first_number(series: pd.Series) -> pd.Series:
    """Extract numeric reward days from values such as '10 days'."""
    text = series.astype("string")
    extracted = text.str.extract(r"(\d+(?:\.\d+)?)", expand=False)
    return pd.to_numeric(extracted, errors="coerce")


def prepare_user_dimension(users: pd.DataFrame, prefix: str) -> pd.DataFrame:
    """Prepare user_logs for referrer/referee joins."""
    keep_columns = [
        column
        for column in (
            "user_id",
            "user_name",
            "phone_number",
            "homeclub",
            "timezone",
            "membership_expired_date",
            "is_deleted",
        )
        if column in users.columns
    ]
    dimension = users[keep_columns].drop_duplicates(subset=["user_id"], keep="last") if "user_id" in keep_columns else pd.DataFrame()
    return dimension.add_prefix(f"{prefix}_")


def join_referral_logs(base: pd.DataFrame, logs: pd.DataFrame) -> pd.DataFrame:
    """Join the latest referral log to each referral."""
    key = first_common_key(base, logs, ("referral_details_id", "referral_id"))
    if key is None:
        logger.warning("Skipping user_referral_logs join: no common referral key found")
        return base

    latest_logs = latest_by_key(logs, key, ("updated_at", "created_at"))
    joined = base.merge(latest_logs, on=key, how="left", suffixes=("", "_log"), validate="m:1")
    for column in ("updated_at", "transaction_id", "referral_status", "referral_status_id", "reward_granted_at"):
        joined = coalesce_columns(joined, column, f"{column}_log")
    return joined


def join_users(base: pd.DataFrame, users: pd.DataFrame) -> pd.DataFrame:
    """Join user_logs twice: once for referrer and once for referee."""
    joined = base.copy()
    referrer_dimension = prepare_user_dimension(users, "referrer")
    if not referrer_dimension.empty and "referrer_id" in joined.columns:
        joined = joined.merge(
            referrer_dimension,
            left_on="referrer_id",
            right_on="referrer_user_id",
            how="left",
            validate="m:1",
        ).drop(columns=["referrer_user_id"])

    referee_dimension = prepare_user_dimension(users, "referee")
    if not referee_dimension.empty and "referee_id" in joined.columns:
        joined = joined.merge(
            referee_dimension,
            left_on="referee_id",
            right_on="referee_user_id",
            how="left",
            validate="m:1",
        ).drop(columns=["referee_user_id"])
    return joined


def join_statuses(base: pd.DataFrame, statuses: pd.DataFrame) -> pd.DataFrame:
    """Join referral status labels."""
    if "referral_status_id" not in base.columns or "referral_status_id" not in statuses.columns:
        logger.warning("Skipping user_referral_statuses join: referral_status_id not available")
        return base
    status_columns = [column for column in ("referral_status_id", "referral_status") if column in statuses.columns]
    latest_statuses = statuses[status_columns].drop_duplicates(subset=["referral_status_id"], keep="last")
    joined = base.merge(latest_statuses, on="referral_status_id", how="left", suffixes=("", "_status"), validate="m:1")
    return coalesce_columns(joined, "referral_status", "referral_status_status")


def join_rewards(base: pd.DataFrame, rewards: pd.DataFrame) -> pd.DataFrame:
    """Join aggregated referral reward data."""
    key = first_common_key(base, rewards, ("referral_reward_id", "referral_details_id", "referral_id"))
    if key is None:
        logger.warning("Skipping referral_rewards join: no common referral key found")
        return base
    reward_columns = [
        column
        for column in rewards.columns
        if column in {key, "reward_value", "num_reward_days", "reward_granted_at", "transaction_id"}
    ]
    aggregated = aggregate_rewards(rewards[reward_columns].copy(), key)
    if "num_reward_days" not in aggregated.columns and "reward_value" in aggregated.columns:
        aggregated["num_reward_days"] = aggregated["reward_value"]
    joined = base.merge(aggregated, on=key, how="left", suffixes=("", "_reward"), validate="m:1")
    return coalesce_columns(joined, "transaction_id", "transaction_id_reward")


def join_transactions(base: pd.DataFrame, transactions: pd.DataFrame) -> pd.DataFrame:
    """Join paid transaction details using the safest available key."""
    transaction_columns = [
        column
        for column in (
            "transaction_id",
            "referral_details_id",
            "referral_id",
            "user_id",
            "transaction_status",
            "transaction_at",
            "transaction_location",
            "transaction_type",
            "transaction_timezone",
        )
        if column in transactions.columns
    ]
    tx = transactions[transaction_columns].copy()

    key = first_common_key(base, tx, ("transaction_id", "referral_details_id", "referral_id"))
    if key is not None:
        latest_tx = latest_by_key(tx, key, ("transaction_at", "updated_at", "created_at"))
        return base.merge(latest_tx, on=key, how="left", suffixes=("", "_tx"), validate="m:1")

    if "referee_id" in base.columns and "user_id" in tx.columns:
        latest_tx = latest_by_key(tx, "user_id", ("transaction_at", "updated_at", "created_at"))
        return base.merge(latest_tx, left_on="referee_id", right_on="user_id", how="left", suffixes=("", "_tx"), validate="m:1")

    logger.warning("Skipping paid_transactions join: no usable transaction key found")
    return base


def join_leads(base: pd.DataFrame, leads: pd.DataFrame) -> pd.DataFrame:
    """Join lead metadata used to classify lead-sourced referrals."""
    key = first_common_key(base, leads, ("lead_id", "referral_id", "referral_details_id"))
    if key is not None:
        keep_columns = [column for column in (key, "source_category", "timezone") if column in leads.columns]
        lead_dimension = latest_by_key(leads[keep_columns].copy(), key, ("updated_at", "created_at"))
        lead_dimension = lead_dimension.rename(
            columns={"source_category": "lead_source_category", "timezone": "lead_timezone"}
        )
        return base.merge(lead_dimension, on=key, how="left", validate="m:1")

    if "referee_id" in base.columns and "lead_id" in leads.columns:
        keep_columns = [column for column in ("lead_id", "source_category", "timezone") if column in leads.columns]
        lead_dimension = latest_by_key(leads[keep_columns].copy(), "lead_id", ("updated_at", "created_at"))
        lead_dimension = lead_dimension.rename(
            columns={"source_category": "lead_source_category", "timezone": "lead_timezone"}
        )
        return base.merge(lead_dimension, left_on="referee_id", right_on="lead_id", how="left", validate="m:1")

    logger.warning("Skipping lead_logs join: no common lead/referral key found")
    return base


def build_referral_model(tables: dict[str, pd.DataFrame], settings: Settings) -> pd.DataFrame:
    """Build the unified referral model from all source tables."""
    cleaned = clean_tables(tables)
    base = cleaned["user_referrals"].copy()
    base["_fact_row_id"] = range(len(base))

    model = join_referral_logs(base, cleaned["user_referral_logs"])
    model = join_users(model, cleaned["user_logs"])
    model = join_statuses(model, cleaned["user_referral_statuses"])
    model = join_rewards(model, cleaned["referral_rewards"])
    model = join_transactions(model, cleaned["paid_transactions"])
    model = coalesce_transaction_columns(model)
    model = join_leads(model, cleaned["lead_logs"])
    model = coalesce_membership_expiration(model)
    model = add_timezone_column(model, settings)
    model = convert_timestamps_to_local_time(model, settings)
    model = add_referral_source_category(model)

    if model["_fact_row_id"].duplicated().any():
        duplicate_count = int(model["_fact_row_id"].duplicated().sum())
        raise ValueError(f"Join created {duplicate_count} duplicate fact rows. Check join keys and source duplicates.")

    return model


def coalesce_membership_expiration(frame: pd.DataFrame) -> pd.DataFrame:
    """Expose the referrer's membership expiration date for fraud checks."""
    result = frame.copy()
    for fallback in ("referrer_membership_expired_date", "referee_membership_expired_date"):
        result = coalesce_columns(result, "membership_expired_date", fallback)
    result = coalesce_columns(result, "is_deleted", "referrer_is_deleted")
    return result


def coalesce_transaction_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Coalesce transaction fields produced by suffix-based joins."""
    result = frame.copy()
    for column in ("transaction_status", "transaction_at", "transaction_location", "transaction_type", "transaction_id"):
        result = coalesce_columns(result, column, f"{column}_tx")
    if "user_id" in result.columns:
        result = result.drop(columns=["user_id"])
    return result


def add_timezone_column(frame: pd.DataFrame, settings: Settings) -> pd.DataFrame:
    """Pick the best available timezone for each referral row."""
    result = frame.copy()
    candidates = [
        column
        for column in (
            "timezone",
            "referrer_timezone",
            "referee_timezone",
            "lead_timezone",
            "transaction_timezone",
        )
        if column in result.columns
    ]
    if candidates:
        result["_local_timezone"] = result[candidates].bfill(axis=1).iloc[:, 0]
    else:
        result["_local_timezone"] = settings.default_timezone
    result["_local_timezone"] = result["_local_timezone"].fillna(settings.default_timezone).astype("string").str.strip()
    result.loc[result["_local_timezone"].eq(""), "_local_timezone"] = settings.default_timezone
    return result


def convert_single_timestamp(value: object, timezone_name: str, default_timezone: str) -> object:
    """Convert one UTC timestamp to a row-specific timezone."""
    if pd.isna(value):
        return pd.NaT
    try:
        timezone = ZoneInfo(str(timezone_name))
    except (ZoneInfoNotFoundError, ValueError):
        timezone = ZoneInfo(default_timezone)
    timestamp = pd.Timestamp(value)
    if timestamp.tzinfo is None:
        timestamp = timestamp.tz_localize("UTC")
    return timestamp.tz_convert(timezone).tz_localize(None)


def convert_timestamps_to_local_time(frame: pd.DataFrame, settings: Settings) -> pd.DataFrame:
    """Convert UTC timestamps to each row's local timezone."""
    result = frame.copy()
    for column in TIMESTAMP_COLUMNS:
        if column not in result.columns:
            continue
        result[column] = [
            convert_single_timestamp(value, timezone_name, settings.default_timezone)
            for value, timezone_name in zip(result[column], result["_local_timezone"])
        ]
    return result


def add_referral_source_category(frame: pd.DataFrame) -> pd.DataFrame:
    """Create referral_source_category using the requested business mapping."""
    result = frame.copy()
    source = result.get("referral_source", pd.Series(index=result.index, dtype="string")).astype("string").str.strip().str.lower()
    result["referral_source_category"] = pd.NA
    result.loc[source.eq("user sign up"), "referral_source_category"] = "Online"
    result.loc[source.eq("draft transaction"), "referral_source_category"] = "Offline"
    if "lead_source_category" in result.columns:
        result.loc[source.eq("lead"), "referral_source_category"] = result.loc[source.eq("lead"), "lead_source_category"]
    return result


def format_timestamp_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Format datetime columns as ISO-like strings for CSV output."""
    result = frame.copy()
    for column in ("referral_at", "transaction_at", "updated_at", "reward_granted_at"):
        if column in result.columns:
            result[column] = pd.to_datetime(result[column], errors="coerce").dt.strftime("%Y-%m-%d %H:%M:%S")
    return result


def finalize_output(model: pd.DataFrame) -> pd.DataFrame:
    """Select strict output columns and ensure no output nulls remain."""
    result = model.copy()
    output_aliases = {
        "referrer_name": "referrer_user_name",
        "referrer_phone_number": "referrer_phone_number",
        "referrer_homeclub": "referrer_homeclub",
        "referee_name": "referee_user_name",
        "referee_phone": "referee_phone_number",
    }
    for target, source in output_aliases.items():
        if target not in result.columns and source in result.columns:
            result[target] = result[source]

    for column in FINAL_COLUMNS:
        if column not in result.columns:
            result[column] = pd.NA

    if "referral_details_id" in result.columns and "_fact_row_id" in result.columns:
        missing_details_id = result["referral_details_id"].isna()
        generated_ids = result["_fact_row_id"].add(1).astype(int)
        result.loc[missing_details_id, "referral_details_id"] = generated_ids[missing_details_id]

    result = format_timestamp_columns(result[FINAL_COLUMNS])
    if "referral_details_id" in result.columns:
        result["referral_details_id"] = pd.to_numeric(result["referral_details_id"], errors="coerce").fillna(0).astype(int)
    if "num_reward_days" in result.columns:
        result["num_reward_days"] = pd.to_numeric(result["num_reward_days"], errors="coerce").fillna(0).astype(int)
    result["is_business_logic_valid"] = result["is_business_logic_valid"].fillna(False).astype(bool)

    text_columns = [
        column
        for column in result.columns
        if column not in {"referral_details_id", "num_reward_days", "is_business_logic_valid"}
    ]
    result[text_columns] = result[text_columns].astype("string").fillna("")
    return result
