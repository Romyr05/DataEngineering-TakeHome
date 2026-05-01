from __future__ import annotations

import pandas as pd

from config import FINAL_COLUMNS
from referral_pipeline.transform import add_referral_source_category, finalize_output


def test_add_referral_source_category_uses_required_mapping() -> None:
    frame = pd.DataFrame(
        {
            "referral_source": ["User Sign Up", "Draft Transaction", "Lead"],
            "lead_source_category": [pd.NA, pd.NA, "Event"],
        }
    )

    result = add_referral_source_category(frame)

    assert result["referral_source_category"].tolist() == ["Online", "Offline", "Event"]


def test_finalize_output_enforces_schema_and_removes_nulls() -> None:
    frame = pd.DataFrame(
        {
            "referral_details_id": ["rd-1"],
            "referral_id": ["r-1"],
            "referral_source": ["Lead"],
            "referral_source_category": ["Event"],
            "referral_at": pd.to_datetime(["2025-01-01"]),
            "referrer_id": ["u-1"],
            "referrer_user_name": ["Ana"],
            "referrer_phone_number": ["123"],
            "referrer_homeclub": ["JKT"],
            "referee_id": ["u-2"],
            "referee_user_name": ["Budi"],
            "referee_phone_number": ["456"],
            "referral_status": ["Berhasil"],
            "num_reward_days": [pd.NA],
            "transaction_id": [pd.NA],
            "transaction_status": [pd.NA],
            "transaction_at": [pd.NaT],
            "transaction_location": [pd.NA],
            "transaction_type": [pd.NA],
            "updated_at": [pd.NaT],
            "reward_granted_at": [pd.NaT],
            "is_business_logic_valid": [False],
        }
    )

    result = finalize_output(frame)

    assert list(result.columns) == FINAL_COLUMNS
    assert not result.isna().any().any()
    assert result.loc[0, "num_reward_days"] == 0
