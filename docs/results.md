# Validation record • 26 December 2026

The Airflow run completed check, silver, gold and kpi in 6 minutes 28 seconds. Counts reconcile across the two transformation layers.

| Measure | Silver | Gold | Difference |
|---|---:|---:|---:|
| Orders | 15,500 | 15,500 | 0 |
| Payment attempts | 17,327 | 17,327 | 0 |
| Refund tickets | 662 | 662 | 0 |

Of 15,500 orders, 12,402 were delivered, 1,098 cancelled and 2,000 still in progress. Delivered order value was 947,295.75. Approved refunds totalled 13,592.46. Currency, commission scale and bonus rules require confirmation before reporting profit or platform revenue.

## Quality checks

- Normalising order references with a leading hash resolved 220 failed matches. All 662 tickets matched.
- Silver retained 79,241 of 80,073 GPS pings. The 832 excess rows explain the duplicate warning. The retained identifiers passed uniqueness testing.
- The selected dbt runs covered 24 views and 93 tests. Silver had one warning and zero errors. Gold had zero warnings and zero errors.
- The local Parquet inventory contained six transaction files, four tracker files and 62 telemetry files. Inventory counts do not establish automated loading.
