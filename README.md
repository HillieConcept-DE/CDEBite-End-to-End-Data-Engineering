# CDEBite | Food delivery analytics

CDEBite connects customers, restaurants and couriers in Lisbon, Porto, Braga and Coimbra. The platform brings together orders, payment attempts, refunds, commercial terms and delivery events so that operations and finance can reconcile what happened to each order.

**Verified results.** The published Docker image read 12 datasets from three live sources. All 235,793 rows matched the reference counts by dataset. Separately, Airflow ran dbt against 12 existing managed Delta tables in Databricks and reconciled the resulting order, payment and refund totals.

**Remaining integration issue.** Databricks denied the Airflow service principal direct access to S3. The source trial stopped before upload. The combined source-to-Gold DAG has yet to complete a live run.

[Management presentation (PDF)](docs/CDEBite_Management.pdf) · [Offline presentation](docs/CDEBite_Management.html) · [Management brief](docs/management.md) · [Verification record](docs/verification.md) · [Setup guide](docs/runbook.md) · [Image delivery and recovery](docs/delivery.md)

## Architecture

Solid arrows show the paths that have run independently. Dashed arrows show the proposed handoff that still needs verification.

```mermaid
flowchart TD
  PG[Supabase PostgreSQL] --> X[Docker extraction]
  GS[Four private Google Sheets] --> X
  S3[S3 events and GPS] --> X
  X --> P[72 Parquet files checked]
  P -. New snapshot .-> L[Private S3 landing prefix]
  L -. Direct read denied .-> B[Databricks Bronze]
  V[Managed volume with 12 Parquet files] -. Alternative to test .-> B
  B --> S[12 Silver views]
  S --> G[12 Gold views]
  G --> K[Reconciled KPIs]
  A[Airflow transformation DAG] --> S
  A --> G
  A --> K
```

The original S3 raw area is in Frankfurt, eu-central-1. A separate inventory of the managed Databricks volume showed 12 Parquet files. The two telemetry datasets each appeared as one batch file there. The live extraction read 31 parts for each dataset. The different file layouts alone cannot establish row-level equivalence.

## Results from the warehouse

| Metric | Snapshot result | Interpretation |
|---|---:|---|
| Orders placed | 15,500 | One row per order |
| Delivered | 12,402 | 80.01% of placed orders |
| Cancelled | 1,098 | 7.08% of placed orders |
| Still open | 2,000 | 437 placed, 744 preparing and 819 picked up |
| Payment attempts | 17,327 | 14,402 succeeded and 2,925 failed |
| Refund tickets | 662 | 336 approved and 326 pending |
| Delivered order value | 947,295.75 | Sum of delivered order amounts |
| Approved refunds | 13,592.46 | Excludes pending tickets |

Amounts retain their source units. Delivered order value does not measure platform revenue or net margin. Finance needs to confirm the commission scale, discount funding and courier cost allocation before the team can publish per-order profitability.

## Data model and quality controls

- **Bronze.** Twelve managed Delta tables preserve source fields and load metadata.
- **Silver.** The staging models standardise identifiers and field types, retain review flags and check relationships. Removing the leading hash from 220 refund references raised the match count from 442 to 662. The original reference remains available.
- **Telemetry.** Silver retained one record per GPS ping ID. Removing 832 duplicate rows reduced the count from 80,073 to 79,241. The duplicate warning remains visible for investigation.
- **Gold.** Three dimensions describe customers, couriers and restaurants. Three facts represent orders, payment attempts and refund tickets. The order fact aggregates attempts, tickets and items independently before joining them to avoid multiplying order amounts. Six marts cover daily, city, delivery, event, marketing and financial performance.
- **Tests.** The tagged builds ran 93 tests across both layers. Silver recorded one warning. Neither build recorded an error.

## Project structure

| Path | Responsibility |
|---|---|
| [ingestion](ingestion/README.md) | Python connectors, Parquet schemas, snapshot loader and offline tests |
| [dbt/models](dbt/models) | Source definitions, staging, dimensions, facts and marts |
| [dbt/tests](dbt/tests) | Relationship, quality and reconciliation checks |
| [dbt/analyses](dbt/analyses) | Queries for delivery segments, repeat orders and session conversion |
| [airflow](airflow) | Docker Compose, DAGs, authentication and failure alerts |
| [infrastructure](infrastructure) | Terraform S3 backend, state versioning, raw bucket and public access block |
| [.github/workflows/cdebite.yml](.github/workflows/cdebite.yml) | Ruff, Python checks, automated tests, Docker build and GHCR publication |
| [scripts](scripts) | Environment preparation and snapshot verification |
| [docs](docs) | Runbook, recovery, results and management recommendations |

## Reproduce the project

### 1. Run offline checks

From the repository root in Windows PowerShell, use Python 3.13 in a new virtual environment.

```powershell
python -m venv .venv-ingestion
.\.venv-ingestion\Scripts\python.exe -m pip install -r .\ingestion\requirements.txt
.\.venv-ingestion\Scripts\python.exe -m unittest discover -s ingestion -p "test_*.py"
```

The four synthetic tests exercise refund preservation, schema checks, destination validation and telemetry cache behaviour. For a private snapshot, use the following command with your own directory.

```powershell
.\.venv-ingestion\Scripts\python.exe .\scripts\verify_snapshot.py "C:\path\to\data\raw"
```

### 2. Configure authorised sources

Use the [ingestion guide](ingestion/README.md) for variable names. The validated Supabase schema was `cde_capstone_project`. Supply a PostgreSQL DSN at runtime. The current Sheets extractor supports Google Application Default Credentials, including the impersonated service account used during the live check. The four private spreadsheet IDs and tab names stay outside Git. Provide AWS access for the authorised source prefixes and a private landing prefix in eu-central-1.

### 3. Run warehouse transformations

Follow the [Airflow setup guide](docs/runbook.md) for the Compose services, warehouse profile and connections. Configure the approved warehouse host and HTTP path for your environment. With the existing Bronze tables available, trigger `cdebite_dbt_transform`. Inspect the check, Silver, Gold and KPI task logs. Validate the final counts against the current sources. A separate deliberate failure in the email test DAG verified Gmail notification delivery.

### 4. Validate a fresh snapshot separately

Read the [delivery guide](docs/delivery.md) before running `cdebite_snapshot_to_gold`. The worker needs runtime secrets and an authorised route from the landing area into Databricks. The implemented loader calls `read_files` on S3 directly. A Unity Catalog volume would require an upload step and a revised read path. The current DAG uses a run-specific schema and requires permission to create it. Never promote unverified tables.

The telemetry cache checks keys and ETags to avoid downloading unchanged source parts. PostgreSQL and Sheets still use full snapshots. The run receipt helps retries reuse completed uploads on a persistent worker volume. The full workflow still needs a live replay test.

## Infrastructure and access

Terraform covers the raw S3 bucket, public access block and versioned remote state storage. The repository does not demonstrate Terraform provisioning for all IAM, networking and warehouse resources. GitHub Actions builds a commit-tagged Docker image and publishes it to GitHub Container Registry after checks pass.

Keep credentials, environment files, private profiles, Terraform state, raw records and unredacted logs outside Git. Review repository and registry access separately before sharing.
