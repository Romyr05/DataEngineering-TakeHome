from __future__ import annotations

import pandas as pd

from referral_pipeline.fraud_rules import apply_business_logic


def test_apply_business_logic_flags_valid_and_invalid_referrals() -> None:
    frame = pd.DataFrame(
        {
            "referral_status": ["Berhasil", "Menunggu", "Berhasil"],
            "reward_value": [10, pd.NA, pd.NA],
            "transaction_id": ["tx-1", "", "tx-3"],
            "transaction_status": ["PAID", "", "PAID"],
            "transaction_type": ["NEW", "", "NEW"],
            "referral_at": pd.to_datetime(["2025-01-10", "2025-01-10", "2025-01-10"]),
            "transaction_at": pd.to_datetime(["2025-01-11", pd.NaT, "2025-01-09"]),
            "membership_expired_date": pd.to_datetime(["2025-02-01", "2025-02-01", "2025-02-01"]),
            "is_deleted": [False, False, False],
            "reward_granted_at": pd.to_datetime(["2025-01-12", pd.NaT, pd.NaT]),
        }
    )

    result = apply_business_logic(frame)

    assert result["is_business_logic_valid"].tolist() == [True, True, False]
