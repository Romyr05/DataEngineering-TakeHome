# Data Dictionary

This report is designed for business users reviewing referral reward legitimacy.

| Output Column | Plain-English Meaning |
|---|---|
| `referral_details_id` | Unique identifier for the detailed referral record being reviewed. |
| `referral_id` | Identifier that groups or labels the referral event. |
| `referral_source` | Where the referral came from, such as online signup, draft transaction, or lead. |
| `referral_source_category` | Higher-level channel category, such as Online, Offline, or the lead category. |
| `referral_at` | Date and time when the referral happened, converted to local time. |
| `referrer_id` | Unique identifier of the person who made the referral. |
| `referrer_name` | Name of the person who made the referral. |
| `referrer_phone_number` | Phone number of the person who made the referral. |
| `referrer_homeclub` | Home club or branch of the person who made the referral. |
| `referee_id` | Unique identifier of the person who was referred. |
| `referee_name` | Name of the person who was referred. |
| `referee_phone` | Phone number of the person who was referred. |
| `referral_status` | Shows whether the referral succeeded, is waiting, or failed. |
| `num_reward_days` | Number of reward days granted for the referral. |
| `transaction_id` | Unique identifier of the paid transaction connected to the referral. |
| `transaction_status` | Payment status of the transaction, such as Paid. |
| `transaction_at` | Date and time when the transaction happened, converted to local time. |
| `transaction_location` | Club, branch, or location where the transaction was made. |
| `transaction_type` | Type of transaction, such as New membership purchase. |
| `updated_at` | Most recent update time for the referral record. |
| `reward_granted_at` | Date and time when the referral reward was granted. |
| `is_business_logic_valid` | Indicates whether the reward pattern looks legitimate or suspicious based on business rules. |
