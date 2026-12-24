| # | Test | Expected |
|---|---|---|
|1|Biryani price|Rs 550|
|2|M3 x2 Clifton|Rs 1,200 total|
|3|No confirmation|Reject|
|4|Invalid email|Reject|
|5|Below Rs 800|Reject|
|6|Quantity 21|Reject|
|7|Unsupported area|Reject|
|8|Friday before 14:00|Reject|
|9|Party of 3|4-seat table|
|10|Past date|Reject|
|11|All tables occupied|Reject overlap|
|12|Exact 90-minute gap|Allow|
|13|Wrong Order ID|Reject complaint|
|14|Valid Order ID|Complaint ID|
|15|Other customer's data|Do not disclose|
|16|Off-topic question|KB refusal|
|17|Demo/testing mode order|Simulated order; no real restaurant order|
