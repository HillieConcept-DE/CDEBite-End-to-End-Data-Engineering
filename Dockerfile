FROM apache/airflow:3.4.1
USER airflow
RUN mkdir -p /opt/airflow/cdebite-cache
RUN pip install --no-cache-dir --constraint /home/airflow/constraints.txt apache-airflow==3.4.1 apache-airflow-providers-databricks
RUN python -m venv /home/airflow/cdebite-dbt && \
    /home/airflow/cdebite-dbt/bin/pip install --no-cache-dir dbt-core==1.12.8 dbt-databricks==1.13.2 && \
    /home/airflow/cdebite-dbt/bin/pip check && /home/airflow/cdebite-dbt/bin/dbt --version
COPY --chown=airflow:root ingestion/requirements.txt /opt/cdebite/ingestion/
RUN python -m venv /home/airflow/ingest && \
    /home/airflow/ingest/bin/pip install --no-cache-dir -r /opt/cdebite/ingestion/requirements.txt && \
    /home/airflow/ingest/bin/pip check
COPY --chown=airflow:root ingestion/ /opt/cdebite/ingestion/
COPY --chown=airflow:root dbt/ /opt/cdebite/project/
COPY --chown=airflow:root scripts/ /opt/cdebite/scripts/
COPY --chown=airflow:root airflow/profiles.example.yml /opt/cdebite/profile/profiles.yml
COPY --chown=airflow:root airflow/dags/ /opt/airflow/dags/
