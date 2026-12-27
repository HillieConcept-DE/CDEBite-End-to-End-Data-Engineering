# Execution record | 26–27 December 2026

The checks below ran separately. Counts describe the tested snapshot. They do not certify future freshness or exact field-by-field equality.

## Live extraction in Docker

The image read the following datasets and validated Parquet file structure and record counts. All twelve counts matched the reference snapshot. The trial removed temporary files and did not upload data or start dbt.

| Source | Dataset | Files | Rows |
|---|---|---:|---:|
| PostgreSQL | Orders | 1 | 15,500 |
| PostgreSQL | Order items | 1 | 38,754 |
| PostgreSQL | Users | 1 | 2,000 |
| PostgreSQL | Couriers | 1 | 150 |
| PostgreSQL | Restaurants | 1 | 120 |
| PostgreSQL | Payment attempts | 1 | 17,327 |
| Google Sheets | Refunds | 1 | 662 |
| Google Sheets | Courier shifts | 1 | 3,472 |
| Google Sheets | Commercial contracts | 1 | 240 |
| Google Sheets | Marketing campaigns | 1 | 5 |
| S3 | App events | 31 | 77,490 |
| S3 | GPS pings | 31 | 80,073 |
| **Total** | **12 datasets** | **72** | **235,793** |

Tested code revision [0eb9b50](https://github.com/HillieConcept-DE/CDEBite-End-to-End-Data-Engineering/commit/0eb9b5094eea5646fb6ddd80f1da2c28d0375ff1). The published image digest was `sha256:0b31c595608fb4bc27718a1fd5e36c66a6ebd2b4b586d6d6c88a6e333ba88d45`.

## Airflow and dbt

The manually triggered transformation run completed its four tasks in about 6 minutes 28 seconds against existing Bronze data. The tagged dbt build logs reported the following results. The pass column includes model builds.

| Layer | Models | Tests | Pass | Warn | Error |
|---|---:|---:|---:|---:|---:|
| Silver | 12 | 52 | 63 | 1 | 0 |
| Gold | 12 | 41 | 53 | 0 | 0 |

Gold reconciled 12,402 delivered + 1,098 cancelled + 2,000 open orders to all 15,500 orders. It also reconciled 17,327 payment attempts and 662 tickets to Silver. A separate failure simulation delivered an email notification.

## Storage access and release criteria

The Airflow SQL identity read 15,500 Bronze orders. Databricks returned `INSUFFICIENT_PERMISSIONS` for both the S3 candidate listing and the direct read of existing S3 orders. No data was written. The SQL Editor user could list 12 files in the managed raw_files volume. That observation does not verify the Airflow identity's effective access.

Before scheduling a complete refresh, verify access under the runtime identity, validate a separate candidate load, rerun all reconciliation checks and replay the run to confirm that retries do not duplicate records. Confirm IAM and networking ownership before expanding Terraform coverage.
