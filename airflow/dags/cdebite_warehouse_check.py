"""Manually verify the CDEBite orders snapshot from an Airflow worker."""

import logging
from datetime import datetime, timedelta, timezone

from airflow.sdk import Connection, dag, task


@dag(
    schedule=None,
    start_date=datetime(2026, 1, 1, tzinfo=timezone.utc),
    catchup=False,
    tags=["cdebite"],
)
def cdebite_warehouse_check():
    @task(retries=1, retry_delay=timedelta(minutes=1), execution_timeout=timedelta(minutes=10))
    def check_raw_orders():
        import requests
        from databricks import sql

        saved = Connection.get("cdebite_databricks")
        host = (saved.host or "").strip().removeprefix("https://").rstrip("/")
        http_path = saved.extra_dejson.get("http_path")
        if not (host and saved.login and saved.password and http_path):
            raise ValueError("Check Host, Login, Password, and the http_path extra in cdebite_databricks.")

        # The service principal's OAuth secret is scoped to SQL.
        with requests.post(
            f"https://{host}/oidc/v1/token",
            auth=(saved.login, saved.password),
            data={"grant_type": "client_credentials", "scope": "sql"},
            timeout=30,
            allow_redirects=False,
        ) as response:
            response.raise_for_status()
            token = response.json()["access_token"]

        with sql.connect(server_hostname=host, http_path=http_path, access_token=token) as warehouse:
            with warehouse.cursor() as cursor:
                cursor.execute(
                    "SELECT COUNT(*), COUNT(DISTINCT order_id) "
                    "FROM workspace.cdebite_capstone.raw_orders"
                )
                rows, unique_ids = cursor.fetchone()

        logging.getLogger(__name__).info("Order rows: %s | Unique order IDs: %s", rows, unique_ids)
        if rows == 0 or rows != unique_ids:
            raise ValueError("Expected a nonempty orders table with one distinct order ID per row.")

    check_raw_orders()


warehouse_check = cdebite_warehouse_check()
