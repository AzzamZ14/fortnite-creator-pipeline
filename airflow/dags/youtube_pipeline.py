"""Daily pipeline: extract public data -> extract own-channel analytics -> dbt build.

Runs inside the docker-compose Airflow (see docker-compose.yml). The project is mounted at /opt/project.
"""
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator

PROJECT = "/opt/project"

default_args = {
    "owner": "azzam",
    "retries": 2,
    "retry_delay": timedelta(minutes=10),
}

with DAG(
    dag_id="youtube_creator_pipeline",
    description="Fortnite creator analytics: YouTube API -> raw JSONL -> dbt/DuckDB",
    start_date=datetime(2026, 12, 1),
    schedule="0 11 * * *",   # 11:00 UTC = 5-6 AM Central, before most uploads
    catchup=False,
    max_active_runs=1,
    default_args=default_args,
    tags=["youtube", "elt"],
) as dag:

    extract_public = BashOperator(
        task_id="extract_public",
        bash_command=f"cd {PROJECT} && python -m ytpipe.cli daily",
    )

    extract_own = BashOperator(
        task_id="extract_own_channel",
        bash_command=f"cd {PROJECT} && python -m ytpipe.cli own",
    )

    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=(
            f"cd {PROJECT}/dbt && dbt seed --profiles-dir . && "
            "dbt build --profiles-dir . --vars \"{own_channel: ${OWN_CHANNEL:-false}}\""
        ),
    )

    [extract_public, extract_own] >> dbt_build
