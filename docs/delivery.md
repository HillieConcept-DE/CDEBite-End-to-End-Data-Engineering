# Source refresh and container delivery

The verified transformation run used existing raw tables. The separate manual DAG below is for a new live validation. This design preserves the previously verified tables. It requires access to the sources and permission to write new schemas.

```mermaid
flowchart TD
  P[PostgreSQL] --> E[Airflow extract]
  G[Four private Google Sheets] --> E
  T[S3 events and GPS] --> C[Compare keys and ETags]
  C --> E
  E --> L[Private S3 Parquet snapshot]
  L --> B[Databricks candidate tables]
  B --> S[dbt Silver and tests]
  S --> M[dbt Gold and tests]
  M --> R[Reconcile orders, attempts and refunds]
```

## Continuous integration and image delivery

The GitHub workflow runs Ruff, bytecode compilation and synthetic tests on pull requests and main pushes. Main builds the root Dockerfile, checks both dbt DAG files and runs offline tests inside the image. It then pushes ghcr.io/OWNER/REPOSITORY:COMMIT_SHA in lowercase using the workflow token. Allow Actions and package writes for this repository. No source credentials are needed in CI. Check package visibility independently. Record the run URL and published digest after success. The older development Dockerfiles only support the original workflow.

## Deploy in an isolated review environment

Use the same Git revision as the image. Follow docs/runbook.md for the base Airflow image, initialisation and connections. Use a clean deployment with its own database and available ports. Stop conflicting stacks first. The snapshot override replaces compose.dbt.yaml for this deployment. Dags are mounted from the matching checkout. Use one worker with a persistent private cache. Restrict DAG authors and access to that worker because source credentials are available to its tasks.

1. Set CDE_IMAGE to the exact image reference from Actions. Authenticate Docker to GHCR with read access if needed. Set CDE_SOURCE_ENV to an absolute path to a private env file and CDE_SHEETS_KEY to the private JSON file outside Git. Use Docker Desktop compatible paths. Keep credentials out of screenshots, repository files and CLI arguments.
2. In the private env file provide the PostgreSQL DSN, four sheet IDs and tabs, and three S3 URIs described in ingestion/README.md. Use private copies of the sheets. Use a short-lived AWS credential chain for Frankfurt. The worker mounts the Google key. Use a new private landing prefix that the Databricks external location can read. Confirm field names, source types and worksheet headers before running.
3. Confirm the workspace and warehouse constants in both dbt DAGs. Configure cdebite_sql and cdebite_gmail as in the runbook. The SQL principal needs to create candidate tables in workspace.cdebite_capstone and separate schemas in workspace. Review access and costs before triggering.
4. From the repository root, after the base image and private airflow/.env are ready, validate and run the isolated stack.

```powershell
$stack = @('-p','cdebite-review','-f','airflow/docker-compose.yaml','-f','airflow/compose.snapshot.yaml')
docker compose @stack config --quiet
docker compose @stack up airflow-init
docker compose @stack up -d
```

5. Trigger cdebite_snapshot_to_gold manually. Validate all five tasks and capture the run label, file counts, row counts, dbt results and final totals. Check updated orders against a fresh baseline. Run again to verify cache reuse. Review the failed-task email if a task exhausts retries. No automatic promotion or schedule is enabled.

## Recovery and limits

Every run gets a separate label. A completed upload receipt on the worker volume freezes its input for retries. Failed uploads can leave unused private S3 prefixes. Review retention and cleanup manually. Preserve the receipt and volume during retries. If lost, launch a fresh run. Delta tables are created once per label and rechecked for counts and rescued data. Models are views in a run-specific schema. Consumers must select a validated schema. The task retries once after two minutes.

Incremental source reads apply to telemetry. Each run lists all keys, downloads new or changed parts and reuses cached parts by key and ETag. This picks up late files. A cold cache reads everything. PostgreSQL and the static sheets use full snapshots. S3 publication and dbt processing are full per run. This is a small-data design with local storage and memory limits. Compare business keys and financial results before any cutover. Never infer profit from delivered value alone.

## Business questions

The dbt analyses are queries to compile and run separately against validated models. They do not create additional marts. session_funnel counts ordered steps for sessions with known users. promo_repeat measures a later delivered order within seven days of first observed use of each code, with a follow-up cutoff. It does not estimate causal uplift. delay_segments splits order-to-pickup and transit by local hour and cuisine, assuming UTC inputs. Check sample sizes before drawing conclusions. Confirm commission units, funding of discounts and courier cost allocation with Finance before calculating contribution margin.
