# Reproducing the transformation layer

Use Docker Desktop with Compose v2 in an isolated local environment. Run from the submission root. The existing Databricks Bronze tables and permission to create views are prerequisites. Review source definitions in dbt/models/staging/cdebite_silver/sources.yml. The transformation DAG currently targets the original workspace and SQL warehouse. Set HOST and HTTP_PATH in the submission DAG to your own approved values before reuse. Review the older warehouse-check DAG separately.

## Prepare a clean checkout

For a fresh checkout only, install cryptography in a Python virtual environment and run `python scripts/init_env.py` from the repository root. Keep airflow/.env private and preserve it for the lifetime of the database. Check local ports before starting a separate stack.

~~~powershell
docker build -t cdebite-submission-base:3.4.1 -f airflow/Dockerfile.databricks airflow
docker build --build-arg WORKER_BASE=cdebite-submission-base:3.4.1 -t cdebite-submission-worker:3.4.1 -f airflow/Dockerfile.dbt airflow
docker compose -p cdebite-review -f airflow/docker-compose.yaml -f airflow/compose.dbt.yaml config --quiet
docker compose -p cdebite-review -f airflow/docker-compose.yaml -f airflow/compose.dbt.yaml up airflow-init
docker compose -p cdebite-review -f airflow/docker-compose.yaml -f airflow/compose.dbt.yaml up -d
~~~

Use only for a new deployment. Keep real credentials out of Git. The profile template contains environment references. The worker mounts it under the dbt filename and writes results to temporary storage.

## Verify

Configure Airflow Generic connections cdebite_sql (workspace host, application ID in Login, OAuth secret in Password) and cdebite_gmail (email address in Login, Google app password in Password). Run cdebite_dbt_check, then cdebite_dbt_transform. Compare the KPI log to the Silver counts. To test notifications, trigger cdebite_gmail_test with simulate_failure false, then true. The second run deliberately fails. Confirm the failure email separately.

The verified workflow ran in the working project. Repeat these checks in a fresh checkout before claiming the submitted layout was tested. Do not infer ingestion freshness from a successful transformation.
