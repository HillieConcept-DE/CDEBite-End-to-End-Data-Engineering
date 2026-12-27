# CDEBite | Food delivery data pipeline

CDEBite operates in Lisbon, Porto, Braga and Coimbra. This project brings transactional records, application events, courier telemetry and four operational trackers together in Databricks. It answers three operational questions. How many orders reached delivery? Do payment attempts and refunds reconcile to the orders? Where can duplicate or malformed records distort the figures?

**Verified scope.** A manual Airflow trigger ran the warehouse check, Silver and Gold dbt builds and KPI reconciliation against existing Bronze data. A separate local audit covered 72 Parquet files. Live extraction, publication to the active Bronze tables and a scheduled source-to-Gold run still require verification.

## Results

| Metric | Observed in the December 2026 snapshot |
|---|---:|
| Orders placed | 15,500 |
| Delivered | 12,402 (80.01%) |
| Cancelled | 1,098 (7.08%) |
| In progress | 2,000 (12.90%) |
| Payment attempts | 17,327 |
| Refund tickets | 662 |
| Delivered order value | 947,295.75 |
| Approved refunds | 13,592.46 |

Gold reconciled to Silver on order count, payment attempts and refund tickets. Payment attempts can repeat for the same order. The order model aggregates payment and refund records independently before joining. Delivered order value measures customer orders. Platform revenue requires separate commission and fee rules. Currency and the commission scale still need confirmation.

## Data flow

```mermaid
flowchart TD
    A[Supabase PostgreSQL] --> P[Parquet snapshots]
    B[Google Sheets] --> P
    C[S3 events and GPS] --> P
    P -. Snapshot counts compared .-> D[Databricks Bronze]
    D --> S[12 Silver views]
    S --> G[12 Gold views]
    G --> K[KPI reconciliation]
```

The source inventory includes 6 PostgreSQL files, 4 tracker files and 62 telemetry files. Combined physical rows total 235,793. The [snapshot audit](docs/snapshot.md) compares individual counts with a previously recorded Bronze baseline. Rows across these sources describe different entities and events.

## Quality controls

- **Refund references.** A relationship test found 220 unmatched order IDs. Removing a leading hash, trimming whitespace and normalising case allowed all 662 tickets to match. The original reference remains available for investigation.
- **Courier telemetry.** For 80,073 GPS rows, 832 IDs had an extra version. The Silver view kept one record per ID, leaving 79,241. The duplicate warning remains visible. Retained rows passed the checked coordinate, speed and battery rules.
- **Build evidence.** The Silver selection ran 12 models and 52 tests with one warning. Gold ran 12 models and 41 tests with no warnings or errors. These counts apply to the tagged builds only.
- **Alerts.** An intentional failure in a separate test DAG delivered a Gmail notification. A fresh SQL OAuth token is requested at the start of each transformation task.

## Reproduce the checks

From the repository root, use an isolated Python environment with PyArrow installed. The following commands use synthetic fixtures first, then an existing private Parquet directory. Keep source data outside Git.

```powershell
python .\ingestion\test_local.py
python .\scripts\verify_snapshot.py "C:\path\to\data\raw"
```

The historical check fails on changed counts by design. Investigate differences before updating a dated baseline. It does not assert that two rows with the same key have identical values.

For a separate source trial see [ingestion instructions](ingestion/README.md). The candidate loader creates separate tables and does not promote them into the active raw tables. For the verified transformation workflow see the [deployment guide](docs/runbook.md). A clean deployment needs a configured Databricks warehouse, the 12 Bronze tables, Airflow connections and Docker. Use a fresh environment file for a new deployment only.

## Repository guide

| Directory | Contents |
|---|---|
| airflow | Docker configuration, SQL connection check, dbt orchestration and email test |
| dbt | Silver cleaning, Gold facts, dimensions, marts and quality checks |
| ingestion | Extraction modules, local audit, S3 upload and candidate table loader |
| infrastructure | Terraform bootstrap and raw storage configuration |
| architecture | [Pipeline diagrams](architecture/pipeline.md) |
| docs | [Run evidence](docs/results.md), snapshot comparison and setup instructions |
| scripts | Local environment initialisation and snapshot verification |

Never commit credentials, private profiles, real environment files, raw data, Terraform state or unsanitised logs. Review deployment-specific settings before sharing the repository.


## Source refresh and image delivery

See the [snapshot DAG and GitHub Actions guide](docs/delivery.md) for the isolated source-to-Gold workflow, incremental telemetry reads, deployment and recovery. Live execution and registry publication require separate verification.
