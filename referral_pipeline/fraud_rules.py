"""Fraud detection business rules for referral rewards."""
from __future__ import annotations

import logging

import pandas as pd

logger = logging.getLogger(__name__)

SUCCESSFUL_STATUS = "berhasil"
WAITING_OR_FAILED_STATUSES = {"menunggu", "tidak berhasil"}
PAID_STATUS = "paid"
NEW_TRANSACTION_TYPE = "new"


def normalized_text(frame: pd.DataFrame, column: str) -> pd.Series:
    """Return a lowercase trimmed string series for robust comparisons."""
    if column not in frame.columns:
        return pd.Series("", index=frame.index, dtype="string")
    return frame[column].astype("string").fillna("").str.strip().str.lower()


def non_empty(frame: pd.DataFrame, column: str) -> pd.Series:
    """Check whether a field has a usable value."""
    if column not in frame.columns:
        return pd.Series(False, index=frame.index)
    return frame[column].notna() & frame[column].astype("string").str.strip().ne("")


def numeric_series(frame: pd.DataFrame, column: str) -> pd.Series:
    """Return a numeric series with missing source columns represented as nulls."""
    if column not in frame.columns:
        return pd.Series(pd.NA, index=frame.index, dtype="Float64")
    return pd.to_numeric(frame[column], errors="coerce")


def datetime_series(frame: pd.DataFrame, column: str) -> pd.Series:
    """Return a datetime series with invalid values coerced to NaT."""
    if column not in frame.columns:
        return pd.Series(pd.NaT, index=frame.index)
    return pd.to_datetime(frame[column], errors="coerce")


def same_calendar_month(left: pd.Series, right: pd.Series) -> pd.Series:
    """Compare two datetime series by year-month."""
    return left.notna() & right.notna() & left.dt.to_period("M").eq(right.dt.to_period("M"))


def apply_business_logic(frame: pd.DataFrame) -> pd.DataFrame:
    """Add is_business_logic_valid based on reward and transaction rules.

    Valid successful referrals require a successful status, a positive reward,
    a paid new transaction after the referral in the same month, active
    membership, a non-deleted referral, and a reward grant timestamp.
    Pending or failed referrals are valid only when no reward exists.
    """
    result = frame.copy()

    referral_status = normalized_text(result, "referral_status")
    transaction_status = normalized_text(result, "transaction_status")
    transaction_type = normalized_text(result, "transaction_type")

    reward_value = numeric_series(result, "reward_value")
    reward_exists = reward_value.gt(0).fillna(False)
    no_reward = reward_value.isna() | reward_value.le(0).fillna(False)

    referral_at = datetime_series(result, "referral_at")
    transaction_at = datetime_series(result, "transaction_at")
    membership_expired_date = datetime_series(result, "membership_expired_date")

    transaction_exists = non_empty(result, "transaction_id")
    reward_granted = datetime_series(result, "reward_granted_at").notna()

    if "is_deleted" in result.columns:
        is_deleted = result["is_deleted"].astype("boolean").fillna(False).astype(bool)
    else:
        is_deleted = pd.Series(False, index=result.index)

    transaction_after_referral = transaction_at.notna() & referral_at.notna() & transaction_at.gt(referral_at)
    transaction_before_referral = transaction_at.notna() & referral_at.notna() & transaction_at.lt(referral_at)
    same_month = same_calendar_month(transaction_at, referral_at)
    active_membership = membership_expired_date.notna() & referral_at.notna() & membership_expired_date.gt(referral_at)

    valid_successful_referral = (
        reward_exists
        & referral_status.eq(SUCCESSFUL_STATUS)
        & transaction_exists
        & transaction_status.eq(PAID_STATUS)
        & transaction_type.eq(NEW_TRANSACTION_TYPE)
        & transaction_after_referral
        & same_month
        & active_membership
        & ~is_deleted
        & reward_granted
    )

    valid_waiting_or_failed_referral = referral_status.isin(WAITING_OR_FAILED_STATUSES) & no_reward

    invalid_reward_status = reward_exists & ~referral_status.eq(SUCCESSFUL_STATUS)
    invalid_reward_without_transaction = reward_exists & ~transaction_exists
    invalid_transaction_without_reward = no_reward & transaction_exists
    invalid_success_without_reward = referral_status.eq(SUCCESSFUL_STATUS) & no_reward
    invalid_transaction_timing = transaction_before_referral

    invalid_any = (
        invalid_reward_status
        | invalid_reward_without_transaction
        | invalid_transaction_without_reward
        | invalid_success_without_reward
        | invalid_transaction_timing
    )

    result["is_business_logic_valid"] = (valid_successful_referral | valid_waiting_or_failed_referral) & ~invalid_any

    logger.info(
        "Business validation complete: %s valid rows, %s invalid rows",
        int(result["is_business_logic_valid"].sum()),
        int((~result["is_business_logic_valid"]).sum()),
    )
    return result
