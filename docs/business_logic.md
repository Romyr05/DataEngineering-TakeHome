# Referral Fraud Detection Rules

The pipeline checks whether each referral reward makes business sense. A row marked `true` in `is_business_logic_valid` looks legitimate. A row marked `false` should be reviewed because it breaks at least one expected rule.

## Valid Successful Referral

A successful referral is considered valid only when all of these are true:

- A reward value exists and is greater than zero.
- The referral status is `Berhasil`.
- A transaction ID exists.
- The transaction status is `PAID`.
- The transaction type is `NEW`.
- The transaction happened after the referral.
- The transaction and referral happened in the same calendar month.
- The referrer's membership expiration date is after the referral date.
- The referrer's account is not marked as deleted.
- A reward grant timestamp exists.

## Valid Waiting or Failed Referral

A referral with status `Menunggu` or `Tidak Berhasil` is valid only when no positive reward value exists.

## Suspicious Patterns

The pipeline marks a referral as invalid when any of these happen:

- A reward exists, but the referral status is not `Berhasil`.
- A reward exists, but there is no transaction ID.
- A transaction exists, but no reward exists.
- The referral status is `Berhasil`, but the reward is missing or zero.
- The transaction happened before the referral.

## Important Notes

- Comparisons are case-insensitive, so `PAID`, `Paid`, and `paid` are treated the same for validation.
- Missing rewards are kept as missing during rule evaluation so the pipeline can correctly detect suspicious reward gaps.
- Nulls are removed only in the final output file after fraud validation has already run.
