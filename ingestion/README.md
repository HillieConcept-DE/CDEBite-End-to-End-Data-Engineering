# CDEBite ingestion

Reconstruction from the notebook operation inventory and the 12 exported Bronze schemas. These are new scripts. Source names, SQL, partitions and credentials need local validation. The original 72-file inventory comprised six PostgreSQL snapshots, four tracker snapshots and 31 daily parts in each telemetry folder. A file count alone does not demonstrate a successful source refresh.

## Local audit

Use Python 3.11–3.13 and an isolated environment. From the submission root use the following commands individually in Windows PowerShell. The audit only needs PyArrow. It reads Parquet metadata, checks source column names against schema.json, requires one snapshot per non-telemetry dataset and reports physical counts. No source access or writes are required. Missing optional ingestion metadata columns are expected. The checks do not compare record contents or guarantee source completeness.

~~~powershell
python -m venv .venv-ingestion
.\.venv-ingestion\Scripts\python.exe -m pip install -r .\ingestion\requirements.txt
.\.venv-ingestion\Scripts\python.exe .\ingestion\run.py audit "$HOME\Desktop\CDEBite_capstone\data\raw"
~~~

## Configuration for a separate live trial

Inject settings via your local environment or secrets manager. No .env file is loaded by these scripts. Do not store keys or exports in the repository.

- CDE_PG_DSN is the authorised Supabase PostgreSQL DSN, with appropriate TLS settings. CDE_PG_SCHEMA defaults to public. Assumes table names matching orders, order_items, users, couriers, restaurants and payments. Uses read-only repeatable-read and fetchall for this small snapshot. Assumes timestamps represent UTC. Verify units and precision before deployment.
- GOOGLE_APPLICATION_CREDENTIALS points to a private service account file. Share the four sheets read-only. Each prefix CDE_REFUNDS, CDE_COURIER_SHIFTS, CDE_MARKETING_CAMPAIGNS_PROMOS and CDE_RESTAURANT_COMMISSION_CONTRACTS requires both _ID and _TAB variables, for example CDE_REFUNDS_ID and CDE_REFUNDS_TAB. First row contains headers. Verify date and number formats. IDs retain their original hash sign for Silver to normalise.
- Configure the standard AWS credential chain. CDE_APP_EVENTS_URI and CDE_DRIVER_GPS_PINGS_URI must specify authorised S3 dataset prefixes for the desired period. Use a private CDE_LANDING_URI such as s3://your-private-bucket/candidate-ingestion in eu-central-1, separate from all source and existing Bronze prefixes. The loader checks bucket region, lists keys and conditionally writes new objects. Single-object uploads only. Databricks needs read access via an authorised external location.
- DATABRICKS_HOST is the AWS workspace hostname without scheme. DATABRICKS_HTTP_PATH is the warehouse HTTP path. DBT_ENV_SECRET_DATABRICKS_TOKEN is a fresh SQL-scoped access token. Existing Airflow connection settings are not automatically available in Windows.

## Explicit live actions

Run only after verifying source mappings and access. With the isolated interpreter, run ingestion/run.py extract PRIVATE_DIRECTORY using a new local directory outside Git. Then run ingestion/run.py upload PRIVATE_DIRECTORY to create a unique landing prefix and private receipt. Finally ingestion/run.py candidate PRIVATE_DIRECTORY creates new Delta tables named workspace.cdebite_capstone.candidate_RUN_DATASET and checks their counts and rescued data. These commands incur storage or compute use. Never upload data to a public bucket. Keep the local receipt private.

Failures can leave partial files or tables. Review the run label before cleanup. No automatic promotion, deletion or overwrite. The existing dbt sources still read raw_* tables. Verify the candidates against a consistent source snapshot before designing a promotion and Airflow orchestration step. No live source refresh or Airbyte sync is claimed.
