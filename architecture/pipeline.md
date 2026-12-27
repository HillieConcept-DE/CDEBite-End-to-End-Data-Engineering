# CDEBite pipeline

The first diagram shows the observed sources and warehouse inventory. The extract and load schedule still needs verification.

```mermaid
flowchart TD
    P[Supabase PostgreSQL] --> T[6 transaction datasets]
    S[Google Sheets] --> G[4 operational trackers]
    A[S3 telemetry] --> E[2 event datasets]
    T --> L[Parquet inventory]
    G --> L
    E --> L
    L -. Load path to verify .-> B[12 Databricks Bronze tables]
```

## Verified transformation run

```mermaid
flowchart TD
    A[Manual Airflow trigger] --> B[Check SQL warehouse]
    B --> C[12 Silver views and 52 tests]
    C --> D[12 Gold views and 41 tests]
    D --> E[Reconcile orders, attempts and tickets]
    E --> F[Log aggregate KPIs]
    B & C & D & E -. Task failure after retries .-> G[Gmail alert callback]
```

Each dbt task requests a SQL-scoped token. A controlled failure verified email delivery on a separate test DAG. Fresh extraction and scheduled operation require separate evidence.
