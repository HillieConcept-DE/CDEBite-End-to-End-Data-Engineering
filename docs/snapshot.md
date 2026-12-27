# Local snapshot reconciliation

Local Parquet metadata compared with the recorded December 2026 Bronze counts. No live SQL query or record-level comparison was performed.

| Dataset | Files | Local rows | Bronze baseline | Delta |
|---|---:|---:|---:|---:|
| orders | 1 | 15,500 | 15,500 | 0 |
| order_items | 1 | 38,754 | 38,754 | 0 |
| users | 1 | 2,000 | 2,000 | 0 |
| couriers | 1 | 150 | 150 | 0 |
| restaurants | 1 | 120 | 120 | 0 |
| payments | 1 | 17,327 | 17,327 | 0 |
| refunds | 1 | 662 | 662 | 0 |
| courier_shifts | 1 | 3,472 | 3,472 | 0 |
| marketing_campaigns_promos | 1 | 5 | 5 | 0 |
| restaurant_commission_contracts | 1 | 240 | 240 | 0 |
| app_events | 31 | 77,490 | 77,490 | 0 |
| driver_gps_pings | 31 | 80,073 | 80,073 | 0 |
| **Total** | **72** | **235,793** | **235,793** | **0** |

The GPS count is before Silver deduplication. The baseline is historical and is not a production freshness threshold.
