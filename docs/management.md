# CDEBite management brief

## What leadership can use today

The warehouse reconciles 15,500 orders across Lisbon, Porto, Braga and Coimbra. At the snapshot cutoff, 12,402 orders had reached delivery, 1,098 had been cancelled and 2,000 remained open. The 80.01% delivered share may change as those open orders close.

## Where to act first

| Decision | Evidence | Recommended action |
|---|---|---|
| Which deliveries need follow-up? | Of the 2,000 open orders, 819 had already been picked up. | Review the age of those orders and their last courier update before classifying any as late. |
| Which support cases need attention? | Of 662 refund tickets, 326 remained pending. Cold food was the largest reason category at 175, followed by wrong orders at 164. | Age the pending queue. Compare pickup and transit times for cold-food cases with other deliveries by city and cuisine. |
| How should Finance count payments? | The system recorded 17,327 attempts for 15,500 orders. Of the attempts, 2,925 failed. | Reconcile successful attempts by order and check for multiple successes before reporting collections. |
| How should Marketing judge promotions? | Raw event totals include 15,495 app opens and 15,500 order placements. | Use ordered session events to measure conversion. Compare seven-day repeat orders only for customers with a complete follow-up window. |

## What changed after cleaning

Support could initially link only 442 of 662 tickets to orders. Normalising the references recovered the remaining 220 links. The GPS feed contained 832 excess records. Keeping one per ping ID left 79,241 records for analysis.

## Decisions still needed

Finance should confirm commission units, who funds each discount and how courier shift costs and bonuses should be allocated. The delivered order value of 947,295.75 and approved refunds of 13,592.46 are separate measures. The available totals do not establish contribution margin.

The engineering team should validate a complete automated refresh under the Airflow service identity before promising a reporting schedule. Extraction and warehouse transformation both passed separately.
